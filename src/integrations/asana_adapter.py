"""
Asana Integration Adapter for Jarvis AI OS.

Provides integration with Asana project management for tasks, projects,
sections, workspaces, teams, users, attachments, comments, tags,
due dates, and dependencies. 判定唯一权威 src/common/asana_value.py
（asana-check 20261226）：写面垃圾零调用拒绝，读面坏行跳过。
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from .base_adapter import (
    BoundedTtlDict,
    AuthType,
    BaseIntegrationAdapter,
    ConnectionStatus,
    IntegrationConfig,
    IntegrationError,
    IntegrationStatus,
    HmacHexWebhookMixin,
)
from src.common.asana_value import (
    asana_bool_value, asana_data_dict, asana_data_rows,
    asana_date_or_raise, asana_date_value, asana_datetime_or_raise,
    asana_dict_rows, asana_dict_value, asana_gid_list_or_raise,
    asana_gid_or_raise, asana_gid_value, asana_kwargs_or_raise,
    asana_opt_fields_or_raise, asana_optional_gid,
    asana_optional_text, asana_string_list_value,
    asana_text_or_raise, asana_text_value, asana_url_value,
    crm_bool_or_raise, crm_int_value, crm_limit_or_raise,
)
from src.common.path_quote import quote_segment


class AsanaTaskStatus(str, Enum):
    """Task completion status."""
    INCOMPLETE = "incomplete"
    COMPLETED = "completed"


class AsanaResourceType(str, Enum):
    """Asana resource types."""
    TASK = "task"
    PROJECT = "project"
    SECTION = "section"
    WORKSPACE = "workspace"
    TEAM = "team"
    USER = "user"
    TAG = "tag"
    STORY = "story"
    ATTACHMENT = "attachment"


class AsanaEventType(str, Enum):
    """Asana webhook event types."""
    ADDED = "added"
    CHANGED = "changed"
    REMOVED = "removed"
    DELETED = "deleted"
    UNDELETED = "undeleted"


@dataclass
class AsanaTask:
    """Represents an Asana task."""
    gid: str = ""
    name: str = ""
    notes: str = ""
    completed: bool = False
    completed_at: Optional[str] = None
    created_at: str = ""
    modified_at: str = ""
    due_on: Optional[str] = None
    due_at: Optional[str] = None
    start_on: Optional[str] = None
    start_at: Optional[str] = None
    assignee_gid: str = ""
    assignee_name: str = ""
    project_gids: List[str] = field(default_factory=list)
    memberships: List[Dict[str, Any]] = field(default_factory=list)
    tags: List[Dict[str, Any]] = field(default_factory=list)
    workspace_gid: str = ""
    parent_gid: str = ""
    num_subtasks: int = 0
    permalink_url: str = ""
    resource_type: AsanaResourceType = AsanaResourceType.TASK
    custom_fields: List[Dict[str, Any]] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.gid = asana_gid_value(self.gid)
        self.name = asana_text_value(self.name)
        self.notes = asana_text_value(self.notes, 100000)
        self.completed = asana_bool_value(self.completed)
        self.completed_at = asana_date_value(self.completed_at)
        self.created_at = asana_date_value(self.created_at) or ""
        self.modified_at = asana_date_value(self.modified_at) or ""
        self.due_on = asana_date_value(self.due_on)
        self.due_at = asana_date_value(self.due_at)
        self.start_on = asana_date_value(self.start_on)
        self.start_at = asana_date_value(self.start_at)
        self.assignee_gid = asana_gid_value(self.assignee_gid)
        self.assignee_name = asana_text_value(self.assignee_name)
        self.project_gids = asana_string_list_value(self.project_gids)
        self.memberships = asana_dict_rows(self.memberships)
        self.tags = asana_dict_rows(self.tags)
        self.workspace_gid = asana_gid_value(self.workspace_gid)
        self.parent_gid = asana_gid_value(self.parent_gid)
        self.num_subtasks = max(0, crm_int_value(self.num_subtasks))
        self.permalink_url = asana_url_value(self.permalink_url)
        if not isinstance(self.resource_type, AsanaResourceType):
            try:
                self.resource_type = AsanaResourceType(self.resource_type)
            except (ValueError, TypeError):
                self.resource_type = AsanaResourceType.TASK
        self.custom_fields = asana_dict_rows(self.custom_fields)
        self.extra = asana_dict_value(self.extra)


@dataclass
class AsanaProject:
    """Represents an Asana project."""
    gid: str
    name: str = ""
    description: str = ""
    notes: str = ""
    color: str = ""
    archived: bool = False
    public: bool = False
    workspace_gid: str = ""
    team_gid: str = ""
    owner_gid: str = ""
    default_view: str = "list"
    created_at: str = ""
    modified_at: str = ""
    due_on: Optional[str] = None
    start_on: Optional[str] = None
    current_status: Optional[Dict[str, Any]] = None
    permalink_url: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.gid = asana_gid_value(self.gid)
        self.name = asana_text_value(self.name)
        self.description = asana_text_value(self.description, 100000)
        self.notes = asana_text_value(self.notes, 100000)
        self.color = asana_text_value(self.color, 64)
        self.archived = asana_bool_value(self.archived)
        self.public = asana_bool_value(self.public)
        self.workspace_gid = asana_gid_value(self.workspace_gid)
        self.team_gid = asana_gid_value(self.team_gid)
        self.owner_gid = asana_gid_value(self.owner_gid)
        self.default_view = asana_text_value(
            self.default_view, 64) or "list"
        self.created_at = asana_date_value(self.created_at) or ""
        self.modified_at = asana_date_value(self.modified_at) or ""
        self.due_on = asana_date_value(self.due_on)
        self.start_on = asana_date_value(self.start_on)
        self.current_status = asana_dict_value(
            self.current_status) or None
        self.permalink_url = asana_url_value(self.permalink_url)
        self.extra = asana_dict_value(self.extra)


@dataclass
class AsanaSection:
    """Represents an Asana section (column in board view)."""
    gid: str
    name: str = ""
    project_gid: str = ""
    created_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.gid = asana_gid_value(self.gid)
        self.name = asana_text_value(self.name)
        self.project_gid = asana_gid_value(self.project_gid)
        self.created_at = asana_date_value(self.created_at) or ""
        self.extra = asana_dict_value(self.extra)


@dataclass
class AsanaWorkspace:
    """Represents an Asana workspace."""
    gid: str
    name: str = ""
    is_organization: bool = False
    email_domains: List[str] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.gid = asana_gid_value(self.gid)
        self.name = asana_text_value(self.name)
        self.is_organization = asana_bool_value(self.is_organization)
        self.email_domains = asana_string_list_value(self.email_domains)
        self.extra = asana_dict_value(self.extra)


@dataclass
class AsanaTeam:
    """Represents an Asana team."""
    gid: str
    name: str = ""
    description: str = ""
    workspace_gid: str = ""
    organization_gid: str = ""
    permalink_url: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.gid = asana_gid_value(self.gid)
        self.name = asana_text_value(self.name)
        self.description = asana_text_value(self.description, 100000)
        self.workspace_gid = asana_gid_value(self.workspace_gid)
        self.organization_gid = asana_gid_value(self.organization_gid)
        self.permalink_url = asana_url_value(self.permalink_url)
        self.extra = asana_dict_value(self.extra)


@dataclass
class AsanaUser:
    """Represents an Asana user."""
    gid: str
    name: str = ""
    email: str = ""
    workspaces: List[Dict[str, Any]] = field(default_factory=list)
    photo: Optional[Dict[str, Any]] = None
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.gid = asana_gid_value(self.gid)
        self.name = asana_text_value(self.name)
        email = asana_text_value(self.email, 320)
        self.email = email if email.count("@") == 1 and not any(
            ch.isspace() for ch in email) else ""
        self.workspaces = asana_dict_rows(self.workspaces)
        self.photo = asana_dict_value(self.photo) or None
        self.extra = asana_dict_value(self.extra)


@dataclass
class AsanaAttachment:
    """Represents an Asana attachment."""
    gid: str
    name: str = ""
    resource_type: str = ""
    resource_subtype: str = ""
    parent_gid: str = ""
    parent_name: str = ""
    download_url: str = ""
    view_url: str = ""
    permanent_url: str = ""
    size: int = 0
    created_at: str = ""
    created_by: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.gid = asana_gid_value(self.gid)
        self.name = asana_text_value(self.name)
        self.resource_type = asana_text_value(self.resource_type, 64)
        self.resource_subtype = asana_text_value(
            self.resource_subtype, 64)
        self.parent_gid = asana_gid_value(self.parent_gid)
        self.parent_name = asana_text_value(self.parent_name)
        self.download_url = asana_url_value(self.download_url)
        self.view_url = asana_url_value(self.view_url)
        self.permanent_url = asana_url_value(self.permanent_url)
        self.size = max(0, crm_int_value(self.size))
        self.created_at = asana_date_value(self.created_at) or ""
        self.created_by = asana_dict_value(self.created_by)
        self.extra = asana_dict_value(self.extra)


@dataclass
class AsanaStory:
    """Represents an Asana story (comment/activity)."""
    gid: str
    resource_type: str = "story"
    resource_subtype: str = "comment_added"
    created_at: str = ""
    created_by: Dict[str, Any] = field(default_factory=dict)
    text: str = ""
    html_text: str = ""
    is_edited: bool = False
    is_pinned: bool = False
    target_gid: str = ""
    target_name: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.gid = asana_gid_value(self.gid)
        self.resource_type = asana_text_value(
            self.resource_type, 64) or "story"
        self.resource_subtype = asana_text_value(
            self.resource_subtype, 64)
        self.created_at = asana_date_value(self.created_at) or ""
        self.created_by = asana_dict_value(self.created_by)
        self.text = asana_text_value(self.text, 100000)
        self.html_text = asana_text_value(self.html_text, 100000)
        self.is_edited = asana_bool_value(self.is_edited)
        self.is_pinned = asana_bool_value(self.is_pinned)
        self.target_gid = asana_gid_value(self.target_gid)
        self.target_name = asana_text_value(self.target_name)
        self.extra = asana_dict_value(self.extra)


@dataclass
class AsanaTag:
    """Represents an Asana tag."""
    gid: str
    name: str = ""
    color: str = ""
    notes: str = ""
    workspace_gid: str = ""
    permalink_url: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.gid = asana_gid_value(self.gid)
        self.name = asana_text_value(self.name)
        self.color = asana_text_value(self.color, 64)
        self.notes = asana_text_value(self.notes, 100000)
        self.workspace_gid = asana_gid_value(self.workspace_gid)
        self.permalink_url = asana_url_value(self.permalink_url)
        self.extra = asana_dict_value(self.extra)


def _nested_gid(data: dict, key: str) -> str:
    nested = data.get(key)
    return asana_gid_value(nested.get("gid")) \
        if isinstance(nested, dict) else ""


def _nested_name(data: dict, key: str) -> str:
    nested = data.get(key)
    return asana_text_value(nested.get("name")) \
        if isinstance(nested, dict) else ""


class AsanaAdapter(HmacHexWebhookMixin, BaseIntegrationAdapter):
    """Asana integration adapter: tasks/projects/sections/
    workspaces/teams/users/attachments/comments/tags/dependencies,
    webhook verification (HmacHexWebhookMixin)."""

    _repr_extras = (('user', '_user_name'),)

    def __init__(self, config: IntegrationConfig):
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        if not config.base_url:
            config.base_url = "https://app.asana.com/api/1.0"
        super().__init__(config)
        self._user_gid: Optional[str] = None
        self._user_name: Optional[str] = None
        self._user_email: Optional[str] = None
        self._workspace_gid: Optional[str] = None
        self._cached_tasks: Dict[str, AsanaTask] = BoundedTtlDict()
        self._cached_projects: Dict[str, AsanaProject] = BoundedTtlDict()

    def connect(self) -> bool:
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Asana API...")
        try:
            result = self._api_call("users/me")
            user_data = asana_data_dict(result)
            user_gid = asana_gid_value(user_data.get("gid"))
            if not user_gid:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "Asana connect: no user gid in response")
            self._user_gid = user_gid
            self._user_name = asana_text_value(user_data.get("name"))
            email = asana_text_value(user_data.get("email"), 320)
            self._user_email = email if email.count("@") == 1 \
                and not any(ch.isspace() for ch in email) else ""
            self._workspace_gid = None
            for row in asana_dict_rows(user_data.get("workspaces")):
                ws_gid = asana_gid_value(row.get("gid"))
                if ws_gid:
                    self._workspace_gid = ws_gid
                    break
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Asana as %s (%s)",
                self._user_name, self._user_email)
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'Asana'
    _disconnect_resets = {"_user_gid": None, "_user_name": None, "_user_email": None, "_workspace_gid": None, "_cached_tasks": BoundedTtlDict, "_cached_projects": BoundedTtlDict, "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "user_name": self._user_name,
            "user_gid": self._user_gid,
            "user_email": self._user_email,
            "workspace_gid": self._workspace_gid,
            "cached_tasks": len(self._cached_tasks),
            "cached_projects": len(self._cached_projects),
        })

    _probe_args = ('users/me',)
    _probe_path = ('data',)
    _probe_key = 'gid'

    def _workspace_or_raise(self, workspace_gid: Any) -> str:
        ws_gid = asana_optional_gid(workspace_gid, "workspace gid") \
            or asana_gid_value(self._workspace_gid)
        if not ws_gid:
            raise ValueError("asana workspace gid is required")
        return ws_gid

    # Tasks -------------------------------------------------------

    def create_task(self, name: str,
                    workspace_gid: Optional[str] = None,
                    project_gid: Optional[str] = None,
                    section_gid: Optional[str] = None,
                    notes: str = "",
                    assignee_gid: str = "",
                    due_on: Optional[str] = None,
                    due_at: Optional[str] = None,
                    start_on: Optional[str] = None,
                    tags: Optional[List[str]] = None,
                    **kwargs: Any) -> AsanaTask:
        extra = asana_kwargs_or_raise(kwargs, {
            "liked": "bool", "hearted": "bool", "parent": "gid",
            "followers": "gid_list", "custom_fields": "json",
            "html_notes": "multiline", "start_at": "datetime",
            "resource_subtype": "text"})
        if due_on and due_at:
            raise ValueError("asana due_on and due_at are exclusive")
        data: Dict[str, Any] = {
            "name": asana_text_or_raise(name, "task name"),
            "workspace": self._workspace_or_raise(workspace_gid),
        }
        project = asana_optional_gid(project_gid, "project gid")
        if project:
            data["projects"] = [project]
        section = asana_optional_gid(section_gid, "section gid")
        if section:
            data["memberships"] = [{"section": section}]
        clean_notes = asana_optional_text(
            notes, "task notes", 100000, multiline=True)
        if clean_notes:
            data["notes"] = clean_notes
        assignee = asana_optional_gid(assignee_gid, "assignee gid")
        if assignee:
            data["assignee"] = assignee
        if due_on:
            data["due_on"] = asana_date_or_raise(due_on, "due_on")
        if due_at:
            data["due_at"] = asana_datetime_or_raise(due_at, "due_at")
        if start_on:
            data["start_on"] = asana_date_or_raise(start_on, "start_on")
        tag_list = asana_gid_list_or_raise(tags, "tags")
        if tag_list:
            data["tags"] = tag_list
        data.update(extra)
        result = self._api_call(
            "tasks", data={"data": data}, http_method="POST")
        task = self._parse_task(asana_data_dict(result))
        if task.gid:
            self._cached_tasks[task.gid] = task
        return task

    def get_task(self, task_gid: str,
                 opt_fields: Optional[str] = None) -> AsanaTask:
        gid = asana_gid_or_raise(task_gid, "task gid")
        params = {}
        if opt_fields:
            params["opt_fields"] = asana_opt_fields_or_raise(opt_fields)
        result = self._api_call(f"tasks/{quote_segment(gid)}",
                                params=params)
        task = self._parse_task(asana_data_dict(result))
        if task.gid:
            self._cached_tasks[task.gid] = task
        return task

    def update_task(self, task_gid: str,
                    name: Optional[str] = None,
                    notes: Optional[str] = None,
                    completed: Optional[bool] = None,
                    assignee_gid: Optional[str] = None,
                    due_on: Optional[str] = None,
                    **kwargs: Any) -> AsanaTask:
        gid = asana_gid_or_raise(task_gid, "task gid")
        data: Dict[str, Any] = asana_kwargs_or_raise(kwargs, {
            "liked": "bool", "hearted": "bool",
            "due_at": "datetime", "start_on": "date",
            "start_at": "datetime", "tags": "gid_list",
            "followers": "gid_list", "custom_fields": "json",
            "html_notes": "multiline", "assignee_status": "text"})
        if name is not None:
            data["name"] = asana_text_or_raise(name, "task name")
        if notes is not None:
            data["notes"] = asana_optional_text(
                notes, "task notes", 100000, multiline=True)
        if completed is not None:
            data["completed"] = crm_bool_or_raise(completed, "completed")
        if assignee_gid is not None:
            data["assignee"] = asana_optional_gid(
                assignee_gid, "assignee gid") or None
        if due_on is not None:
            data["due_on"] = asana_date_or_raise(due_on, "due_on") \
                if due_on else None
        if not data:
            raise ValueError("asana update_task needs a field")
        result = self._api_call(
            f"tasks/{quote_segment(gid)}", data={"data": data},
            http_method="PUT")
        task = self._parse_task(asana_data_dict(result))
        if task.gid:
            self._cached_tasks[task.gid] = task
        return task

    def delete_task(self, task_gid: str) -> bool:
        gid = asana_gid_or_raise(task_gid, "task gid")
        self._api_call(f"tasks/{quote_segment(gid)}",
                       http_method="DELETE")
        self._cached_tasks.pop(gid, None)
        return True

    def list_tasks(self, project_gid: Optional[str] = None,
                   section_gid: Optional[str] = None,
                   workspace_gid: Optional[str] = None,
                   assignee_gid: Optional[str] = None,
                   completed_since: Optional[str] = None,
                   modified_since: Optional[str] = None,
                   limit: int = 100,
                   **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 100)}
        params.update(asana_kwargs_or_raise(kwargs, {
            "opt_fields": "text", "offset": "text"}))
        if "opt_fields" in params:
            params["opt_fields"] = asana_opt_fields_or_raise(
                params["opt_fields"])
        if completed_since:
            params["completed_since"] = asana_datetime_or_raise(
                completed_since, "completed_since")
        if modified_since:
            params["modified_since"] = asana_datetime_or_raise(
                modified_since, "modified_since")
        assignee = asana_optional_gid(assignee_gid, "assignee gid")
        if assignee:
            params["assignee"] = assignee
        project = asana_optional_gid(project_gid, "project gid")
        section = asana_optional_gid(section_gid, "section gid")
        workspace = asana_optional_gid(workspace_gid, "workspace gid")
        if project:
            path = f"projects/{quote_segment(project)}/tasks"
        elif section:
            path = f"sections/{quote_segment(section)}/tasks"
        elif workspace:
            path = f"workspaces/{quote_segment(workspace)}/tasks"
        else:
            raise ValueError(
                "asana project/section/workspace gid is required")
        result = self._api_call(path, params=params)
        tasks = [self._parse_task(row) for row in asana_data_rows(result)]
        for task in tasks:
            if task.gid:
                self._cached_tasks[task.gid] = task
        next_page = result.get("next_page") \
            if isinstance(result, dict) else None
        return {"tasks": tasks,
                "next_page": asana_dict_value(next_page) or None}

    def _parse_task(self, data: Dict[str, Any]) -> AsanaTask:
        if not isinstance(data, dict):
            data = {}
        projects = data.get("projects")
        project_gids = []
        if isinstance(projects, list):
            for row in projects[:1000]:
                gid = asana_gid_value(row.get("gid")) \
                    if isinstance(row, dict) else ""
                if gid and gid not in project_gids:
                    project_gids.append(gid)
        return AsanaTask(
            gid=data.get("gid", ""),
            name=data.get("name", ""),
            notes=data.get("notes", ""),
            completed=data.get("completed", False),
            completed_at=data.get("completed_at"),
            created_at=data.get("created_at", ""),
            modified_at=data.get("modified_at", ""),
            due_on=data.get("due_on"),
            due_at=data.get("due_at"),
            start_on=data.get("start_on"),
            start_at=data.get("start_at"),
            assignee_gid=_nested_gid(data, "assignee"),
            assignee_name=_nested_name(data, "assignee"),
            project_gids=project_gids,
            memberships=data.get("memberships", []),
            tags=data.get("tags", []),
            workspace_gid=_nested_gid(data, "workspace"),
            parent_gid=_nested_gid(data, "parent"),
            num_subtasks=data.get("num_subtasks", 0),
            permalink_url=data.get("permalink_url", ""),
            custom_fields=data.get("custom_fields", []),
            extra=data,
        )

    # Projects ----------------------------------------------------

    def create_project(self, name: str,
                       workspace_gid: Optional[str] = None,
                       team_gid: str = "",
                       description: str = "",
                       public: bool = False,
                       **kwargs: Any) -> AsanaProject:
        extra = asana_kwargs_or_raise(kwargs, {
            "archived": "bool", "color": "text",
            "default_view": "text", "due_on": "date",
            "start_on": "date", "owner": "gid",
            "custom_fields": "json", "html_notes": "multiline"})
        data: Dict[str, Any] = {
            "name": asana_text_or_raise(name, "project name"),
            "workspace": self._workspace_or_raise(workspace_gid),
            "public": crm_bool_or_raise(public, "public"),
        }
        team = asana_optional_gid(team_gid, "team gid")
        if team:
            data["team"] = team
        notes = asana_optional_text(
            description, "project description", 100000, multiline=True)
        if notes:
            data["notes"] = notes
        data.update(extra)
        result = self._api_call(
            "projects", data={"data": data}, http_method="POST")
        project = self._parse_project(asana_data_dict(result))
        if project.gid:
            self._cached_projects[project.gid] = project
        return project

    def get_project(self, project_gid: str) -> AsanaProject:
        gid = asana_gid_or_raise(project_gid, "project gid")
        result = self._api_call(f"projects/{quote_segment(gid)}")
        project = self._parse_project(asana_data_dict(result))
        if project.gid:
            self._cached_projects[project.gid] = project
        return project

    def update_project(self, project_gid: str,
                       name: Optional[str] = None,
                       notes: Optional[str] = None,
                       **kwargs: Any) -> AsanaProject:
        gid = asana_gid_or_raise(project_gid, "project gid")
        data: Dict[str, Any] = asana_kwargs_or_raise(kwargs, {
            "archived": "bool", "public": "bool", "color": "text",
            "default_view": "text", "due_on": "date",
            "start_on": "date", "owner": "gid", "team": "gid",
            "description": "multiline", "custom_fields": "json",
            "html_notes": "multiline"})
        if name is not None:
            data["name"] = asana_text_or_raise(name, "project name")
        if notes is not None:
            data["notes"] = asana_optional_text(
                notes, "project notes", 100000, multiline=True)
        if not data:
            raise ValueError("asana update_project needs a field")
        result = self._api_call(
            f"projects/{quote_segment(gid)}", data={"data": data},
            http_method="PUT")
        project = self._parse_project(asana_data_dict(result))
        if project.gid:
            self._cached_projects[project.gid] = project
        return project

    def delete_project(self, project_gid: str) -> bool:
        gid = asana_gid_or_raise(project_gid, "project gid")
        self._api_call(f"projects/{quote_segment(gid)}",
                       http_method="DELETE")
        self._cached_projects.pop(gid, None)
        return True

    def list_projects(self, workspace_gid: Optional[str] = None,
                      team_gid: Optional[str] = None,
                      archived: bool = False,
                      limit: int = 100) -> List[AsanaProject]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 100),
            "archived": str(
                crm_bool_or_raise(archived, "archived")).lower()}
        team = asana_optional_gid(team_gid, "team gid")
        if team:
            path = f"teams/{quote_segment(team)}/projects"
        else:
            ws_gid = self._workspace_or_raise(workspace_gid)
            path = f"workspaces/{quote_segment(ws_gid)}/projects"
        result = self._api_call(path, params=params)
        return [self._parse_project(row)
                for row in asana_data_rows(result)]

    def _parse_project(self, data: Dict[str, Any]) -> AsanaProject:
        if not isinstance(data, dict):
            data = {}
        return AsanaProject(
            gid=data.get("gid", ""),
            name=data.get("name", ""),
            description=data.get("description", ""),
            notes=data.get("notes", ""),
            color=data.get("color", ""),
            archived=data.get("archived", False),
            public=data.get("public", False),
            workspace_gid=_nested_gid(data, "workspace"),
            team_gid=_nested_gid(data, "team"),
            owner_gid=_nested_gid(data, "owner"),
            default_view=data.get("default_view", "list"),
            created_at=data.get("created_at", ""),
            modified_at=data.get("modified_at", ""),
            due_on=data.get("due_on"),
            start_on=data.get("start_on"),
            current_status=data.get("current_status"),
            permalink_url=data.get("permalink_url", ""),
            extra=data,
        )

    # Sections ----------------------------------------------------

    def create_section(self, project_gid: str,
                       name: str,
                       insert_before: str = "",
                       insert_after: str = "") -> AsanaSection:
        project = asana_gid_or_raise(project_gid, "project gid")
        data: Dict[str, Any] = {
            "name": asana_text_or_raise(name, "section name")}
        before = asana_optional_gid(insert_before, "insert_before gid")
        after = asana_optional_gid(insert_after, "insert_after gid")
        if before and after:
            raise ValueError(
                "asana insert_before/insert_after are exclusive")
        if before:
            data["insert_before"] = before
        if after:
            data["insert_after"] = after
        result = self._api_call(
            f"projects/{quote_segment(project)}/sections",
            data={"data": data}, http_method="POST")
        row = asana_data_dict(result)
        return AsanaSection(
            gid=row.get("gid", ""), name=row.get("name", ""),
            project_gid=project,
            created_at=row.get("created_at", ""), extra=row)

    def list_sections(self, project_gid: str) -> List[AsanaSection]:
        project = asana_gid_or_raise(project_gid, "project gid")
        result = self._api_call(
            f"projects/{quote_segment(project)}/sections")
        return [AsanaSection(
            gid=row.get("gid", ""), name=row.get("name", ""),
            project_gid=project,
            created_at=row.get("created_at", ""), extra=row)
            for row in asana_data_rows(result)]

    def delete_section(self, section_gid: str) -> bool:
        gid = asana_gid_or_raise(section_gid, "section gid")
        self._api_call(f"sections/{quote_segment(gid)}",
                       http_method="DELETE")
        return True

    # Workspaces and teams ----------------------------------------

    def list_workspaces(self) -> List[AsanaWorkspace]:
        result = self._api_call("workspaces")
        return [AsanaWorkspace(
            gid=row.get("gid", ""), name=row.get("name", ""),
            is_organization=row.get("is_organization", False),
            email_domains=row.get("email_domains", []), extra=row)
            for row in asana_data_rows(result)]

    def list_teams(self, workspace_gid: str,
                   user_gid: Optional[str] = None) -> List[AsanaTeam]:
        workspace = asana_gid_or_raise(workspace_gid, "workspace gid")
        user = asana_optional_gid(user_gid, "user gid")
        if user:
            path = f"users/{quote_segment(user)}/teams"
            params = {"organization": workspace}
        else:
            path = f"organizations/{quote_segment(workspace)}/teams"
            params = {}
        result = self._api_call(path, params=params)
        return [AsanaTeam(
            gid=row.get("gid", ""), name=row.get("name", ""),
            description=row.get("description", ""),
            workspace_gid=workspace, organization_gid=workspace,
            permalink_url=row.get("permalink_url", ""), extra=row)
            for row in asana_data_rows(result)]

    # Users --------------------------------------------------------

    def get_user(self, user_gid: str = "me") -> AsanaUser:
        gid = asana_gid_or_raise(user_gid, "user gid")
        result = self._api_call(f"users/{quote_segment(gid)}")
        row = asana_data_dict(result)
        return AsanaUser(
            gid=row.get("gid", ""), name=row.get("name", ""),
            email=row.get("email", ""),
            workspaces=row.get("workspaces", []),
            photo=row.get("photo"), extra=row)

    def list_users(self, workspace_gid: Optional[str] = None,
                   limit: int = 100) -> List[AsanaUser]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 100)}
        workspace = asana_optional_gid(workspace_gid, "workspace gid") \
            or asana_gid_value(self._workspace_gid)
        if workspace:
            params["workspace"] = workspace
        result = self._api_call("users", params=params)
        return [AsanaUser(
            gid=row.get("gid", ""), name=row.get("name", ""),
            email=row.get("email", ""), photo=row.get("photo"),
            extra=row) for row in asana_data_rows(result)]

    # Attachments and comments (stories) --------------------------

    def _parse_attachment(self, row: dict,
                          parent_gid: str = "") -> AsanaAttachment:
        return AsanaAttachment(
            gid=row.get("gid", ""), name=row.get("name", ""),
            resource_type=row.get("resource_type", ""),
            resource_subtype=row.get("resource_subtype", ""),
            parent_gid=_nested_gid(row, "parent") or parent_gid,
            parent_name=_nested_name(row, "parent"),
            download_url=row.get("download_url", ""),
            view_url=row.get("view_url", ""),
            permanent_url=row.get("permanent_url", ""),
            size=row.get("size", 0),
            created_at=row.get("created_at", ""),
            created_by=row.get("created_by", {}), extra=row)

    def list_attachments(self, parent_gid: str) -> List[AsanaAttachment]:
        parent = asana_gid_or_raise(parent_gid, "parent gid")
        result = self._api_call(
            f"tasks/{quote_segment(parent)}/attachments")
        return [self._parse_attachment(row, parent)
                for row in asana_data_rows(result)]

    def get_attachment(self, attachment_gid: str) -> AsanaAttachment:
        gid = asana_gid_or_raise(attachment_gid, "attachment gid")
        result = self._api_call(f"attachments/{quote_segment(gid)}")
        return self._parse_attachment(asana_data_dict(result))

    def _parse_story(self, row: dict,
                     task_gid: str = "") -> AsanaStory:
        return AsanaStory(
            gid=row.get("gid", ""),
            resource_type=row.get("resource_type", "story"),
            resource_subtype=row.get("resource_subtype", ""),
            created_at=row.get("created_at", ""),
            created_by=row.get("created_by", {}),
            text=row.get("text", ""),
            html_text=row.get("html_text", ""),
            is_edited=row.get("is_edited", False),
            is_pinned=row.get("is_pinned", False),
            target_gid=_nested_gid(row, "target") or task_gid,
            target_name=_nested_name(row, "target"), extra=row)

    def create_comment(self, task_gid: str,
                       text: str,
                       is_pinned: bool = False,
                       **kwargs: Any) -> AsanaStory:
        gid = asana_gid_or_raise(task_gid, "task gid")
        data: Dict[str, Any] = asana_kwargs_or_raise(kwargs, {
            "html_text": "multiline", "liked": "bool",
            "hearted": "bool"})
        data["text"] = asana_text_or_raise(
            text, "comment text", 100000, multiline=True)
        data["is_pinned"] = crm_bool_or_raise(is_pinned, "is_pinned")
        result = self._api_call(
            f"tasks/{quote_segment(gid)}/stories",
            data={"data": data}, http_method="POST")
        return self._parse_story(asana_data_dict(result), gid)

    def list_stories(self, task_gid: str,
                     limit: int = 100) -> List[AsanaStory]:
        gid = asana_gid_or_raise(task_gid, "task gid")
        params = {"limit": crm_limit_or_raise(limit, 100)}
        result = self._api_call(
            f"tasks/{quote_segment(gid)}/stories", params=params)
        return [self._parse_story(row, gid)
                for row in asana_data_rows(result)]

    # Tags ---------------------------------------------------------

    def create_tag(self, name: str,
                   workspace_gid: Optional[str] = None,
                   color: str = "",
                   notes: str = "") -> AsanaTag:
        workspace = self._workspace_or_raise(workspace_gid)
        data: Dict[str, Any] = {
            "name": asana_text_or_raise(name, "tag name"),
            "workspace": workspace}
        clean_color = asana_optional_text(color, "tag color", 64)
        if clean_color:
            data["color"] = clean_color
        clean_notes = asana_optional_text(
            notes, "tag notes", 100000, multiline=True)
        if clean_notes:
            data["notes"] = clean_notes
        result = self._api_call(
            "tags", data={"data": data}, http_method="POST")
        row = asana_data_dict(result)
        return AsanaTag(
            gid=row.get("gid", ""), name=row.get("name", ""),
            color=row.get("color", ""), notes=row.get("notes", ""),
            workspace_gid=workspace,
            permalink_url=row.get("permalink_url", ""), extra=row)

    def list_tags(self, workspace_gid: Optional[str] = None
                  ) -> List[AsanaTag]:
        workspace = self._workspace_or_raise(workspace_gid)
        result = self._api_call(
            f"workspaces/{quote_segment(workspace)}/tags")
        return [AsanaTag(
            gid=row.get("gid", ""), name=row.get("name", ""),
            color=row.get("color", ""), notes=row.get("notes", ""),
            workspace_gid=workspace,
            permalink_url=row.get("permalink_url", ""), extra=row)
            for row in asana_data_rows(result)]

    def _tag_task(self, action: str, task_gid: str, tag_gid: str) -> bool:
        """add/remove_tag_to_task 唯一判定（backend-five23）。"""
        if action not in ("addTag", "removeTag"):
            raise ValueError("invalid asana tag action")
        task = asana_gid_or_raise(task_gid, "task gid")
        tag = asana_gid_or_raise(tag_gid, "tag gid")
        self._api_call(
            f"tasks/{quote_segment(task)}/{quote_segment(action)}",
            data={"data": {"tag": tag}}, http_method="POST")
        return True

    def add_tag_to_task(self, task_gid: str, tag_gid: str) -> bool:
        return self._tag_task("addTag", task_gid, tag_gid)

    def remove_tag_from_task(self, task_gid: str, tag_gid: str) -> bool:
        return self._tag_task("removeTag", task_gid, tag_gid)

    # Dependencies -------------------------------------------------

    def _set_dependency(self, action: str, task_gid: str,
                        depends_on_gid: str) -> bool:
        """add/remove_dependency 唯一判定（backend-five22）。"""
        if action not in ("addDependencies", "removeDependencies"):
            raise ValueError("invalid asana dependency action")
        task = asana_gid_or_raise(task_gid, "task gid")
        depends = asana_gid_or_raise(depends_on_gid, "depends_on gid")
        self._api_call(
            f"tasks/{quote_segment(task)}/{quote_segment(action)}",
            data={"data": {"depends_on": [depends]}},
            http_method="POST")
        return True

    def add_dependency(self, task_gid: str,
                       depends_on_gid: str) -> bool:
        """Make a task depend on another task. Returns True on success."""
        return self._set_dependency("addDependencies", task_gid,
                                    depends_on_gid)

    def remove_dependency(self, task_gid: str,
                          depends_on_gid: str) -> bool:
        """Remove a task dependency. Returns True on success."""
        return self._set_dependency("removeDependencies", task_gid,
                                    depends_on_gid)

    # Internal API call helper -------------------------------------

    def _api_call(self, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  data: Optional[Dict[str, Any]] = None,
                  http_method: str = "GET") -> Dict[str, Any]:
        return self._path_json_api_call(
            path, params, data, http_method,
            label="Asana", rate_limit_retry_after=60)
