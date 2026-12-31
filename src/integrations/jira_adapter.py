"""
Jira Integration Adapter for Jarvis AI OS.

Provides integration with Jira for issue management, JQL search,
project info, user management, sprint and board management,
and comments/attachments.
"""

from __future__ import annotations

import base64
import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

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
from src.common.jira_value import (
    crm_bool_or_raise, crm_config_text, crm_config_timeout,
    crm_config_token, crm_deep_copy, crm_float_value, crm_int_value,
    crm_limit_or_raise, crm_offset_or_raise, crm_retry_after,
    crm_text_value, crm_total_value, jira_account_id_or_raise,
    jira_adf_text, jira_base_url, jira_board_type_or_none,
    jira_custom_fields_or_raise, jira_date_or_raise,
    jira_extra_value, jira_identity_ok, jira_sprint_name,
    jira_url_value,
    jira_fields_or_none, jira_issue_key_or_raise,
    jira_labels_or_none, jira_name_list_or_none,
    jira_optional_text_or_raise, jira_positive_id_or_raise,
    jira_project_key_or_raise, jira_rows, jira_sprint_state_or_none,
    jira_story_points_or_raise, jira_text_or_raise,
    jira_transition_fields_or_raise,
)
from src.common.path_quote import quote_segment


class JiraIssueType(str, Enum):
    """Common Jira issue types."""
    TASK = "Task"
    BUG = "Bug"
    STORY = "Story"
    EPIC = "Epic"
    SUBTASK = "Sub-task"
    IMPROVEMENT = "Improvement"
    NEW_FEATURE = "New Feature"


class JiraPriority(str, Enum):
    """Jira priority names."""
    HIGHEST = "Highest"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
    LOWEST = "Lowest"


class JiraIssueState(str, Enum):
    """Jira issue states."""
    OPEN = "opened"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CLOSED = "closed"
    ALL = "all"


class JiraCaseStatus(str, Enum):
    """Jira case/issue status names."""
    TO_DO = "To Do"
    IN_PROGRESS = "In Progress"
    DONE = "Done"
    CANCELLED = "Cancelled"


@dataclass
class JiraIssue:
    """Represents a Jira issue."""
    key: str
    summary: str
    issue_type: str = ""
    status: str = ""
    priority: str = ""
    description: str = ""
    project_key: str = ""
    project_name: str = ""
    assignee_name: str = ""
    assignee_email: str = ""
    reporter_name: str = ""
    reporter_email: str = ""
    labels: List[str] = field(default_factory=list)
    components: List[str] = field(default_factory=list)
    created: str = ""
    updated: str = ""
    resolved: str = ""
    due_date: str = ""
    story_points: float = 0.0
    epic_link: str = ""
    sprint: str = ""
    url: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        for f, lim in (("key", 96), ("summary", 500),
                       ("issue_type", 128), ("status", 255),
                       ("priority", 128), ("description", 100000),
                       ("project_key", 64), ("project_name", 255),
                       ("assignee_name", 255), ("assignee_email", 320),
                       ("reporter_name", 255), ("reporter_email", 320),
                       ("created", 64), ("updated", 64),
                       ("resolved", 64), ("due_date", 64),
                       ("epic_link", 96), ("sprint", 255)):
            setattr(self, f, crm_text_value(getattr(self, f), lim))
        self.labels = _clean_text_list(self.labels)
        self.components = _clean_text_list(self.components)
        points = crm_float_value(self.story_points)
        self.story_points = points if points > 0 else 0.0
        self.url = jira_url_value(self.url)
        self.extra = jira_extra_value(self.extra)


@dataclass
class JiraProject:
    """Represents a Jira project."""
    key: str
    name: str
    id: str = ""
    description: str = ""
    project_type: str = ""
    lead_name: str = ""
    avatar_url: str = ""
    url: str = ""
    issue_types: List[str] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        for f, lim in (("key", 64), ("name", 255), ("id", 64),
                       ("description", 10000), ("project_type", 128),
                       ("lead_name", 255)):
            setattr(self, f, crm_text_value(getattr(self, f), lim))
        self.avatar_url = jira_url_value(self.avatar_url)
        self.url = jira_url_value(self.url)
        self.issue_types = _clean_text_list(self.issue_types)
        self.extra = jira_extra_value(self.extra)


@dataclass
class JiraUser:
    """Represents a Jira user."""
    account_id: str
    display_name: str
    email_address: str = ""
    active: bool = True
    avatar_url: str = ""
    time_zone: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.account_id = crm_text_value(self.account_id, 255)
        self.display_name = crm_text_value(self.display_name, 255)
        self.email_address = crm_text_value(self.email_address, 320)
        self.active = self.active is True
        self.avatar_url = jira_url_value(self.avatar_url)
        self.time_zone = crm_text_value(self.time_zone, 128)
        self.extra = jira_extra_value(self.extra)


@dataclass
class JiraSprint:
    """Represents a Jira sprint."""
    id: int
    name: str
    state: str = ""
    board_id: int = 0
    start_date: str = ""
    end_date: str = ""
    complete_date: str = ""
    goal: str = ""
    origin_board_id: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = _clean_nonneg_int(self.id)
        self.name = crm_text_value(self.name, 255)
        self.state = crm_text_value(self.state, 64)
        self.board_id = _clean_nonneg_int(self.board_id)
        for f in ("start_date", "end_date", "complete_date"):
            setattr(self, f, crm_text_value(getattr(self, f), 64))
        self.goal = crm_text_value(self.goal, 2000)
        self.origin_board_id = _clean_nonneg_int(self.origin_board_id)
        self.extra = jira_extra_value(self.extra)


@dataclass
class JiraBoard:
    """Represents a Jira board."""
    id: int
    name: str
    type: str = ""
    project_key: str = ""
    url: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = _clean_nonneg_int(self.id)
        self.name = crm_text_value(self.name, 255)
        self.type = crm_text_value(self.type, 64)
        self.project_key = crm_text_value(self.project_key, 64)
        self.url = jira_url_value(self.url)
        self.extra = jira_extra_value(self.extra)


@dataclass
class JiraComment:
    """Represents a Jira issue comment."""
    id: str
    body: str
    author_name: str = ""
    author_email: str = ""
    created: str = ""
    updated: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = crm_text_value(self.id, 64)
        self.body = crm_text_value(self.body, 100000)
        self.author_name = crm_text_value(self.author_name, 255)
        self.author_email = crm_text_value(self.author_email, 320)
        self.created = crm_text_value(self.created, 64)
        self.updated = crm_text_value(self.updated, 64)
        self.extra = jira_extra_value(self.extra)


@dataclass
class JiraAttachment:
    """Represents a Jira issue attachment."""
    id: str
    filename: str
    size: int = 0
    mime_type: str = ""
    author_name: str = ""
    created: str = ""
    content_url: str = ""
    thumbnail_url: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = crm_text_value(self.id, 64)
        self.filename = crm_text_value(self.filename, 255)
        self.size = _clean_nonneg_int(self.size)
        self.mime_type = crm_text_value(self.mime_type, 255)
        self.author_name = crm_text_value(self.author_name, 255)
        self.created = crm_text_value(self.created, 64)
        self.content_url = jira_url_value(self.content_url)
        self.thumbnail_url = jira_url_value(self.thumbnail_url)
        self.extra = jira_extra_value(self.extra)


@dataclass
class JiraSearchResult:
    """Result from a JQL search."""
    issues: List[JiraIssue]
    total: int
    start_at: int
    max_results: int

    def __post_init__(self):
        self.issues = [i for i in self.issues
                       if isinstance(i, JiraIssue)] \
            if isinstance(self.issues, (list, tuple)) else []
        self.total = _clean_nonneg_int(self.total)
        self.start_at = _clean_nonneg_int(self.start_at)
        self.max_results = _clean_nonneg_int(self.max_results)


def _clean_text_list(value: Any) -> List[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return []
    return [t for t in (crm_text_value(x, 255)
                        for x in list(value)[:200]) if t]


def _clean_nonneg_int(value: Any) -> int:
    return max(crm_int_value(value), 0)


class JiraAdapter(BaseIntegrationAdapter):
    """
    Jira integration adapter for Jarvis AI OS.

    Supports Jira Cloud REST API v3 with:
    - Issue management (create, update, transition, delete)
    - JQL-based issue search with pagination
    - Project listing and info
    - User search and management
    - Sprint and board management (Agile/Scrum)
    - Comments and attachments on issues
    """

    def __init__(self, config: IntegrationConfig):
        """
        Initialize Jira adapter.

        Uses email + API token via Basic Auth for Jira Cloud,
        or PAT via Bearer token for Jira Data Center.

        Args:
            config: Integration config.
                    For Jira Cloud: auth_type=BASIC_AUTH with username=email,
                    password=API token.
                    base_url should be the Jira instance URL
                    (e.g., https://your-domain.atlassian.net/).
        """
        # 配置形状判定归 jira_value：垃圾 base_url 拒绝（无官方
        # 默认实例），name/凭据/超时垃圾不 repr 骑行进请求头。
        config.base_url = jira_base_url(config.base_url)
        config.name = crm_config_text(config.name, "jira")
        config.username = crm_config_text(config.username, "") or None
        config.password = crm_config_token(config.password)
        config.access_token = crm_config_token(config.access_token)
        config.api_key = crm_config_token(config.api_key)
        config.timeout = crm_config_timeout(config.timeout)
        if not isinstance(config.auth_type, AuthType) \
                or config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BASIC_AUTH
        super().__init__(config)
        self._current_user: Optional[str] = None
        self._server_info: Optional[Dict[str, Any]] = None

    # ------------------------------------------------------------------
    # Base interface
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        """Connect to Jira and validate credentials."""
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Jira API...")

        try:
            # Get current user info
            myself = self._api_call("GET", "rest/api/3/myself")
            if not jira_identity_ok(myself):
                self._status = ConnectionStatus.ERROR
                raise self._handle_error("Jira myself response malformed")
            self._current_user = crm_text_value(
                myself.get("displayName"), 255)
            # Get server info
            try:
                info = self._api_call("GET", "rest/api/3/serverInfo")
                self._server_info = info if isinstance(info, dict) \
                    else None
            except Exception:
                pass

            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Jira as %s", self._current_user,
            )
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'Jira'
    _disconnect_resets = {"_current_user": None, "_server_info": None, "_session": None}

    def get_status(self) -> IntegrationStatus:
        info = self._server_info if isinstance(
            self._server_info, dict) else {}
        return self._build_status({
            "current_user": crm_text_value(self._current_user, 255),
            "server_title": crm_text_value(
                info.get("serverTitle"), 255) or None,
            "server_version": crm_text_value(
                info.get("version"), 64) or None,
            "base_url": self.config.base_url,
        })

    _probe_args = ('GET', 'rest/api/3/myself')
    _probe_key = 'accountId'

    # ------------------------------------------------------------------
    # Issue management
    # ------------------------------------------------------------------

    def create_issue(self, project_key: str, summary: str,
                     issue_type: str = "Task",
                     description: str = "",
                     priority: Optional[str] = None,
                     assignee_id: Optional[str] = None,
                     reporter_id: Optional[str] = None,
                     labels: Optional[List[str]] = None,
                     components: Optional[List[str]] = None,
                     due_date: Optional[str] = None,
                     story_points: Optional[float] = None,
                     epic_link: Optional[str] = None,
                     custom_fields: Optional[Dict[str, Any]] = None
                     ) -> JiraIssue:
        """
        Create a new Jira issue.

        Args:
            project_key: Project key (e.g., "PROJ").
            summary: Issue summary/title.
            issue_type: Issue type name.
            description: Issue description (ADF format or plain text).
            priority: Priority name.
            assignee_id: Account ID of assignee.
            reporter_id: Account ID of reporter.
            labels: List of labels.
            components: List of component names.
            due_date: Due date (YYYY-MM-DD).
            story_points: Story points estimate.
            epic_link: Epic key to link.
            custom_fields: Additional custom fields.

        Returns:
            Created JiraIssue.
        """
        # 写面形状先全判后调用，垃圾零调用拒绝；custom_fields
        # 只认 customfield_*，绝不覆盖具名字段。
        fields: Dict[str, Any] = {
            "project": {"key": jira_project_key_or_raise(project_key)},
            "summary": jira_text_or_raise(summary, "summary", 500),
            "issuetype": {"name": jira_text_or_raise(
                issue_type, "issue_type", 128)},
        }
        description = jira_optional_text_or_raise(
            description, "description", 100000, multiline=True)
        if description:
            fields["description"] = self._text_to_adf(description)
        if priority is not None:
            fields["priority"] = {"name": jira_text_or_raise(
                priority, "priority", 128)}
        if assignee_id is not None:
            fields["assignee"] = {"accountId":
                                  jira_account_id_or_raise(
                                      assignee_id, "assignee_id")}
        if reporter_id is not None:
            fields["reporter"] = {"accountId":
                                  jira_account_id_or_raise(
                                      reporter_id, "reporter_id")}
        clean_labels = jira_labels_or_none(labels)
        if clean_labels:
            fields["labels"] = clean_labels
        clean_components = jira_name_list_or_none(components)
        if clean_components:
            fields["components"] = [{"name": c}
                                    for c in clean_components]
        if due_date is not None:
            fields["duedate"] = jira_date_or_raise(due_date, "due_date")
        if story_points is not None:
            fields["customfield_10016"] = \
                jira_story_points_or_raise(story_points)
        if epic_link is not None:
            fields["customfield_10014"] = \
                jira_issue_key_or_raise(epic_link)
        fields.update(jira_custom_fields_or_raise(custom_fields))

        data = self._api_call(
            "POST", "rest/api/3/issue", json_body={"fields": fields},
        )
        key = data.get("key") if isinstance(data, dict) else None
        return self.get_issue(jira_issue_key_or_raise(key))

    def get_issue(self, issue_key: str,
                  fields: Optional[List[str]] = None,
                  expand: Optional[str] = None) -> JiraIssue:
        """
        Get a specific issue by key.

        Args:
            issue_key: Issue key (e.g., "PROJ-123").
            fields: List of fields to return (None = all).
            expand: Optional expand parameter.

        Returns:
            JiraIssue object.
        """
        issue_key = jira_issue_key_or_raise(issue_key)
        params: Dict[str, Any] = {}
        clean_fields = jira_fields_or_none(fields)
        if clean_fields:
            params["fields"] = ",".join(clean_fields)
        expand = jira_optional_text_or_raise(expand, "expand", 512)
        if expand:
            params["expand"] = expand

        data = self._api_call(
            "GET", f"rest/api/3/issue/{quote_segment(issue_key)}", params=params,
        )
        return self._parse_issue(data)

    def update_issue(self, issue_key: str,
                     summary: Optional[str] = None,
                     description: Optional[str] = None,
                     priority: Optional[str] = None,
                     assignee_id: Optional[str] = None,
                     labels: Optional[List[str]] = None,
                     due_date: Optional[str] = None,
                     custom_fields: Optional[Dict[str, Any]] = None
                     ) -> bool:
        """
        Update issue fields.

        Returns:
            True if update succeeded.
        """
        issue_key = jira_issue_key_or_raise(issue_key)
        fields: Dict[str, Any] = {}
        if summary is not None:
            fields["summary"] = jira_text_or_raise(
                summary, "summary", 500)
        if description is not None:
            fields["description"] = self._text_to_adf(
                jira_optional_text_or_raise(
                    description, "description", 100000, multiline=True))
        if priority is not None:
            fields["priority"] = {"name": jira_text_or_raise(
                priority, "priority", 128)}
        if assignee_id is not None:
            fields["assignee"] = {"accountId":
                                  jira_account_id_or_raise(
                                      assignee_id, "assignee_id")}
        if labels is not None:
            fields["labels"] = jira_labels_or_none(labels) or []
        if due_date is not None:
            fields["duedate"] = jira_date_or_raise(due_date, "due_date")
        fields.update(jira_custom_fields_or_raise(custom_fields))

        if not fields:
            return False

        return self._call_bool(
            "PUT", f"rest/api/3/issue/{quote_segment(issue_key)}",
            json_body={"fields": fields},
        )

    def transition_issue(self, issue_key: str,
                         transition_name: str,
                         comment: Optional[str] = None,
                         fields: Optional[Dict[str, Any]] = None) -> bool:
        """
        Transition an issue through its workflow.

        Args:
            issue_key: Issue key.
            transition_name: Name of the transition (e.g., "In Progress", "Done").
            comment: Optional comment to add.
            fields: Optional fields to set during transition.

        Returns:
            True if transition succeeded.
        """
        issue_key = jira_issue_key_or_raise(issue_key)
        transition_name = jira_text_or_raise(
            transition_name, "transition_name", 255)
        comment = jira_optional_text_or_raise(
            comment, "comment", 100000, multiline=True)
        clean_fields = jira_transition_fields_or_raise(fields)
        transitions_data = self._api_call(
            "GET", f"rest/api/3/issue/{quote_segment(issue_key)}/transitions",
        )
        transitions = jira_rows(transitions_data, "transitions")

        # 坏行跳过；id 只认文字/整数 token，垃圾行不冒充命中。
        transition_id = None
        for t in transitions:
            name = t.get("name")
            tid = t.get("id")
            if isinstance(name, str) \
                    and name.lower() == transition_name.lower() \
                    and isinstance(tid, (str, int)) \
                    and not isinstance(tid, bool) and str(tid).strip():
                transition_id = str(tid).strip()
                break

        if not transition_id:
            available = [t.get("name") for t in transitions
                         if isinstance(t.get("name"), str)]
            raise self._handle_error(
                f"Transition '{transition_name}' not found. "
                f"Available: {available}"
            )

        payload: Dict[str, Any] = {"transition": {"id": transition_id}}
        if comment:
            payload["update"] = {
                "comment": [
                    {"add": {"body": self._text_to_adf(comment)}},
                ],
            }
        if clean_fields:
            payload["fields"] = clean_fields

        return self._call_bool(
            "POST",
            f"rest/api/3/issue/{quote_segment(issue_key)}/transitions",
            json_body=payload,
        )

    def delete_issue(self, issue_key: str) -> bool:
        """Delete an issue. Returns True on success."""
        issue_key = jira_issue_key_or_raise(issue_key)
        return self._delete_bool(f"rest/api/3/issue/{quote_segment(issue_key)}")

    def assign_issue(self, issue_key: str, account_id: str) -> bool:
        """Assign an issue to a user. Use None for unassigned."""
        issue_key = jira_issue_key_or_raise(issue_key)
        account_id = None if account_id is None else \
            jira_account_id_or_raise(account_id)
        return self._call_bool(
            "PUT", f"rest/api/3/issue/{quote_segment(issue_key)}/assignee",
            json_body={"accountId": account_id},
        )

    # ------------------------------------------------------------------
    # JQL Search
    # ------------------------------------------------------------------

    def search_issues(self, jql: str,
                      start_at: int = 0,
                      max_results: int = 50,
                      fields: Optional[List[str]] = None,
                      expand: Optional[str] = None
                      ) -> JiraSearchResult:
        """
        Search issues using JQL (Jira Query Language).

        Args:
            jql: JQL query string.
            start_at: Pagination offset.
            max_results: Results per page (default 50, max ~100).
            fields: Fields to include.
            expand: Optional expand parameter.

        Returns:
            JiraSearchResult with issues list and pagination info.
        """
        payload: Dict[str, Any] = {
            "jql": jira_text_or_raise(jql, "jql", 10000, multiline=True),
            "startAt": crm_offset_or_raise(start_at),
            "maxResults": crm_limit_or_raise(max_results, 100),
        }
        clean_fields = jira_fields_or_none(fields)
        if clean_fields:
            payload["fields"] = clean_fields
        expand = jira_optional_text_or_raise(expand, "expand", 512)
        if expand:
            payload["expand"] = expand

        data = self._api_call(
            "POST", "rest/api/3/search", json_body=payload,
        )
        issues = [self._parse_issue(i) for i in jira_rows(data, "issues")]
        return JiraSearchResult(
            issues=issues,
            total=crm_total_value(data),
            start_at=max(crm_int_value(
                data.get("startAt") if isinstance(data, dict)
                else None), 0),
            max_results=max(crm_int_value(
                data.get("maxResults") if isinstance(data, dict)
                else None), 0),
        )

    def search_all_issues(self, jql: str,
                          fields: Optional[List[str]] = None,
                          max_pages: int = 10,
                          page_size: int = 50) -> List[JiraIssue]:
        """
        Fetch all issues matching a JQL query (paginated).

        Args:
            jql: JQL query.
            fields: Fields to include.
            max_pages: Maximum pages to fetch (prevents runaway queries).
            page_size: Results per page.

        Returns:
            List of all matching JiraIssue objects.
        """
        max_pages = crm_limit_or_raise(max_pages, 1000)
        page_size = crm_limit_or_raise(page_size, 100)
        all_issues: List[JiraIssue] = []
        start_at = 0
        pages = 0

        while pages < max_pages:
            result = self.search_issues(
                jql, start_at=start_at, max_results=page_size, fields=fields,
            )
            all_issues.extend(result.issues)
            pages += 1

            if start_at + len(result.issues) >= result.total:
                break
            start_at += len(result.issues)

            if not result.issues:
                break

        return all_issues

    # ------------------------------------------------------------------
    # Project info
    # ------------------------------------------------------------------

    def list_projects(self,
                      start_at: int = 0,
                      max_results: int = 50) -> List[JiraProject]:
        """List all projects accessible to the user."""
        data = self._api_call(
            "GET", "rest/api/3/project/search",
            params={"startAt": crm_offset_or_raise(start_at),
                    "maxResults": crm_limit_or_raise(max_results, 100)},
        )
        return [self._parse_project(p) for p in jira_rows(data, "values")]

    def get_project(self, project_key: str) -> JiraProject:
        """Get detailed project info."""
        project_key = jira_project_key_or_raise(project_key)
        data = self._api_call("GET", f"rest/api/3/project/{quote_segment(project_key)}")
        return self._parse_project(data)

    def get_project_statuses(self, project_key: str) -> List[Dict[str, Any]]:
        """Get all statuses for a project."""
        project_key = jira_project_key_or_raise(project_key)
        data = self._api_call(
            "GET", f"rest/api/3/project/{quote_segment(project_key)}/statuses",
        )
        return [crm_deep_copy(r) for r in jira_rows(data)]

    def get_project_versions(self, project_key: str,
                             start_at: int = 0,
                             max_results: int = 50) -> List[Dict[str, Any]]:
        """Get versions/releases for a project."""
        project_key = jira_project_key_or_raise(project_key)
        data = self._api_call(
            "GET", f"rest/api/3/project/{quote_segment(project_key)}/version",
            params={"startAt": crm_offset_or_raise(start_at),
                    "maxResults": crm_limit_or_raise(max_results, 100)},
        )
        return [crm_deep_copy(r) for r in jira_rows(data, "values")]

    # ------------------------------------------------------------------
    # User management
    # ------------------------------------------------------------------

    def get_current_user(self) -> JiraUser:
        """Get the currently authenticated user."""
        data = self._api_call("GET", "rest/api/3/myself")
        return self._parse_user(data)

    def get_user(self, account_id: str) -> JiraUser:
        """Get a user by account ID."""
        data = self._api_call(
            "GET", "rest/api/3/user",
            params={"accountId": jira_account_id_or_raise(account_id)},
        )
        return self._parse_user(data)

    def search_users(self, query: str,
                     start_at: int = 0,
                     max_results: int = 50) -> List[JiraUser]:
        """Search for users by name or email."""
        data = self._api_call(
            "GET", "rest/api/3/user/search",
            params={"query": jira_text_or_raise(query, "query", 512),
                    "startAt": crm_offset_or_raise(start_at),
                    "maxResults": crm_limit_or_raise(max_results, 100)},
        )
        return [self._parse_user(u) for u in jira_rows(data)]

    def find_users_by_name(self, username: str,
                           start_at: int = 0,
                           max_results: int = 50) -> List[JiraUser]:
        """Find users by username."""
        data = self._api_call(
            "GET", "rest/api/3/user/search",
            params={"username": jira_text_or_raise(
                    username, "username", 255),
                    "startAt": crm_offset_or_raise(start_at),
                    "maxResults": crm_limit_or_raise(max_results, 100)},
        )
        return [self._parse_user(u) for u in jira_rows(data)]

    # ------------------------------------------------------------------
    # Sprint and board management
    # ------------------------------------------------------------------

    def list_boards(self, project_key_or_id: Optional[str] = None,
                    board_type: Optional[str] = None,
                    name: Optional[str] = None,
                    start_at: int = 0,
                    max_results: int = 50) -> Tuple[List[JiraBoard], int]:
        """
        List agile boards.

        Args:
            project_key_or_id: Filter by project key or ID.
            board_type: Filter by type ("scrum", "kanban").
            name: Filter by name.
            start_at: Pagination offset.
            max_results: Results per page.

        Returns:
            Tuple of (boards list, total count).
        """
        params: Dict[str, Any] = {
            "startAt": crm_offset_or_raise(start_at),
            "maxResults": crm_limit_or_raise(max_results, 100)}
        if project_key_or_id is not None:
            params["projectKeyOrId"] = jira_text_or_raise(
                project_key_or_id, "project_key_or_id", 128)
        clean_type = jira_board_type_or_none(board_type)
        if clean_type:
            params["type"] = clean_type
        name = jira_optional_text_or_raise(name, "name", 255)
        if name:
            params["name"] = name

        data = self._api_call(
            "GET", "rest/agile/1.0/board", params=params,
        )
        boards = [self._parse_board(b) for b in jira_rows(data, "values")]
        return boards, crm_total_value(data)

    def get_board(self, board_id: int) -> JiraBoard:
        """Get a specific board."""
        board_id = jira_positive_id_or_raise(board_id, "board_id")
        data = self._api_call("GET", f"rest/agile/1.0/board/{quote_segment(board_id)}")
        return self._parse_board(data)

    def list_sprints(self, board_id: int,
                     state: Optional[str] = None,
                     start_at: int = 0,
                     max_results: int = 50) -> Tuple[List[JiraSprint], int]:
        """
        List sprints for a board.

        Args:
            board_id: Board ID.
            state: Filter by state ("active", "closed", "future").
            start_at: Pagination offset.
            max_results: Results per page.

        Returns:
            Tuple of (sprints list, total count).
        """
        board_id = jira_positive_id_or_raise(board_id, "board_id")
        params: Dict[str, Any] = {
            "startAt": crm_offset_or_raise(start_at),
            "maxResults": crm_limit_or_raise(max_results, 100)}
        clean_state = jira_sprint_state_or_none(state)
        if clean_state:
            params["state"] = clean_state

        data = self._api_call(
            "GET", f"rest/agile/1.0/board/{quote_segment(board_id)}/sprint", params=params,
        )
        sprints = [self._parse_sprint(s, board_id)
                   for s in jira_rows(data, "values")]
        return sprints, crm_total_value(data)

    def get_sprint(self, sprint_id: int) -> JiraSprint:
        """Get a specific sprint."""
        sprint_id = jira_positive_id_or_raise(sprint_id, "sprint_id")
        data = self._api_call("GET", f"rest/agile/1.0/sprint/{quote_segment(sprint_id)}")
        origin = data.get("originBoardId", 0) \
            if isinstance(data, dict) else 0
        return self._parse_sprint(data, max(crm_int_value(origin), 0))

    def get_sprint_issues(self, sprint_id: int,
                          start_at: int = 0,
                          max_results: int = 50,
                          jql: Optional[str] = None
                          ) -> Tuple[List[JiraIssue], int]:
        """Get issues in a sprint."""
        sprint_id = jira_positive_id_or_raise(sprint_id, "sprint_id")
        params: Dict[str, Any] = {
            "startAt": crm_offset_or_raise(start_at),
            "maxResults": crm_limit_or_raise(max_results, 100)}
        jql = jira_optional_text_or_raise(
            jql, "jql", 10000, multiline=True)
        if jql:
            params["jql"] = jql

        data = self._api_call(
            "GET", f"rest/agile/1.0/sprint/{quote_segment(sprint_id)}/issue", params=params,
        )
        issues = [self._parse_issue(i) for i in jira_rows(data, "issues")]
        return issues, crm_total_value(data)

    def start_sprint(self, sprint_id: int,
                     name: Optional[str] = None,
                     start_date: Optional[str] = None,
                     end_date: Optional[str] = None,
                     goal: Optional[str] = None) -> bool:
        """Start a sprint."""
        sprint_id = jira_positive_id_or_raise(sprint_id, "sprint_id")
        payload: Dict[str, Any] = {"state": "active"}
        if name is not None:
            payload["name"] = jira_text_or_raise(name, "name", 255)
        if start_date is not None:
            payload["startDate"] = jira_date_or_raise(
                start_date, "start_date")
        if end_date is not None:
            payload["endDate"] = jira_date_or_raise(end_date, "end_date")
        if goal is not None:
            payload["goal"] = jira_optional_text_or_raise(
                goal, "goal", 2000, multiline=True)

        return self._call_bool(
            "POST", f"rest/agile/1.0/sprint/{quote_segment(sprint_id)}",
            json_body=payload,
        )

    def complete_sprint(self, sprint_id: int,
                        end_date: Optional[str] = None) -> bool:
        """Complete a sprint."""
        sprint_id = jira_positive_id_or_raise(sprint_id, "sprint_id")
        payload: Dict[str, Any] = {"state": "closed"}
        if end_date is not None:
            payload["endDate"] = jira_date_or_raise(end_date, "end_date")

        return self._call_bool(
            "POST", f"rest/agile/1.0/sprint/{quote_segment(sprint_id)}",
            json_body=payload,
        )

    # ------------------------------------------------------------------
    # Comments
    # ------------------------------------------------------------------

    def list_comments(self, issue_key: str,
                      start_at: int = 0,
                      max_results: int = 50) -> Tuple[List[JiraComment], int]:
        """List comments on an issue."""
        issue_key = jira_issue_key_or_raise(issue_key)
        data = self._api_call(
            "GET", f"rest/api/3/issue/{quote_segment(issue_key)}/comment",
            params={"startAt": crm_offset_or_raise(start_at),
                    "maxResults": crm_limit_or_raise(max_results, 100)},
        )
        comments = [self._parse_comment(c)
                    for c in jira_rows(data, "comments")]
        return comments, crm_total_value(data)

    def add_comment(self, issue_key: str, body: str,
                    is_public: bool = True) -> JiraComment:
        """
        Add a comment to an issue.

        Args:
            issue_key: Issue key.
            body: Comment text.
            is_public: Whether comment is visible to all.

        Returns:
            Created JiraComment.
        """
        issue_key = jira_issue_key_or_raise(issue_key)
        # is_public 只认真 bool：假值字符串此前真值读成公开，
        # 本想私密的评论变公开。
        is_public = crm_bool_or_raise(is_public, "is_public")
        payload: Dict[str, Any] = {"body": self._text_to_adf(
            jira_text_or_raise(body, "body", 100000, multiline=True))}
        if not is_public:
            payload["visibility"] = {
                "type": "role",
                "value": "Administrators",
            }

        data = self._api_call(
            "POST", f"rest/api/3/issue/{quote_segment(issue_key)}/comment",
            json_body=payload,
        )
        return self._parse_comment(data)

    def update_comment(self, issue_key: str, comment_id: str,
                       body: str) -> bool:
        """Update an existing comment."""
        issue_key = jira_issue_key_or_raise(issue_key)
        comment_id = str(jira_positive_id_or_raise(
            comment_id, "comment_id"))
        return self._call_bool(
            "PUT",
            f"rest/api/3/issue/{quote_segment(issue_key)}/comment/{quote_segment(comment_id)}",
            json_body={"body": self._text_to_adf(jira_text_or_raise(
                body, "body", 100000, multiline=True))},
        )

    def delete_comment(self, issue_key: str, comment_id: str) -> bool:
        """Delete a comment."""
        issue_key = jira_issue_key_or_raise(issue_key)
        comment_id = str(jira_positive_id_or_raise(
            comment_id, "comment_id"))
        return self._delete_bool(f"rest/api/3/issue/{quote_segment(issue_key)}/comment/{quote_segment(comment_id)}")

    # ------------------------------------------------------------------
    # Attachments
    # ------------------------------------------------------------------

    def list_attachments(self, issue_key: str) -> List[JiraAttachment]:
        """List attachments on an issue."""
        issue_key = jira_issue_key_or_raise(issue_key)
        data = self._api_call("GET", f"rest/api/3/issue/{quote_segment(issue_key)}")
        fields = data.get("fields") if isinstance(data, dict) else None
        attachment_data = jira_rows(fields, "attachment") \
            if isinstance(fields, dict) else []
        return [self._parse_attachment(a) for a in attachment_data]

    def add_attachment(self, issue_key: str,
                       filename: str,
                       file_content: bytes,
                       content_type: str = "application/octet-stream"
                       ) -> List[JiraAttachment]:
        """
        Add an attachment to an issue.

        Args:
            issue_key: Issue key.
            filename: Name of the file.
            file_content: Raw file bytes.
            content_type: MIME type.

        Returns:
            List of created JiraAttachment objects.

        Raises:
            NotImplementedError: Multipart upload is not implemented;
                this method must never return ``[]`` as if an upload
                had succeeded while silently dropping the file.
        """
        jira_issue_key_or_raise(issue_key)
        jira_text_or_raise(filename, "filename", 255)
        if not isinstance(file_content, (bytes, bytearray)):
            raise ValueError("invalid jira file_content")
        jira_text_or_raise(content_type, "content_type", 255)
        raise NotImplementedError(
            "Jira attachment upload is not implemented: multipart "
            "upload to rest/api/3/issue/{issue_key}/attachments is not "
            "wired in this adapter, so the file was not uploaded."
        )

    def delete_attachment(self, attachment_id: str) -> bool:
        """Delete an attachment."""
        attachment_id = str(jira_positive_id_or_raise(
            attachment_id, "attachment_id"))
        try:
            self._api_call("DELETE", f"rest/api/3/attachment/{quote_segment(attachment_id)}")
            return True
        except Exception:
            self._logger.exception(
                "Failed to delete Jira attachment %s", attachment_id
            )
            return False

    # ------------------------------------------------------------------
    # Parsing helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _nested_name(value: Any, key: str = "name",
                     limit: int = 255) -> str:
        return crm_text_value(value.get(key), limit) \
            if isinstance(value, dict) else ""

    def _parse_issue(self, data: Dict[str, Any]) -> JiraIssue:
        if not isinstance(data, dict):
            data = {}
        fields = data.get("fields")
        if not isinstance(fields, dict):
            fields = {}
        base_url = crm_text_value(
            getattr(self.config, "base_url", ""), 2048).rstrip("/")
        key = crm_text_value(data.get("key"), 96)
        labels = fields.get("labels")
        if isinstance(labels, str):
            labels = [labels]
        clean_labels = [t for t in (
            crm_text_value(x, 255) for x in labels[:200])
            if t] if isinstance(labels, list) else []
        components = [name for name in (
            self._nested_name(c) for c in jira_rows(
                fields, "components")) if name]
        # 故事点只认约定字段 customfield_10016 真有限数；
        # 此前任一数值 customfield 都被启发式冒充故事点。
        points = crm_float_value(fields.get("customfield_10016"))
        return JiraIssue(
            key=key,
            summary=crm_text_value(fields.get("summary"), 500),
            issue_type=self._nested_name(fields.get("issuetype"), limit=128),
            status=self._nested_name(fields.get("status")),
            priority=self._nested_name(fields.get("priority"), limit=128),
            description=jira_adf_text(fields.get("description")),
            project_key=self._nested_name(fields.get("project"), "key", 64),
            project_name=self._nested_name(fields.get("project")),
            assignee_name=self._nested_name(
                fields.get("assignee"), "displayName"),
            assignee_email=self._nested_name(
                fields.get("assignee"), "emailAddress", 320),
            reporter_name=self._nested_name(
                fields.get("reporter"), "displayName"),
            reporter_email=self._nested_name(
                fields.get("reporter"), "emailAddress", 320),
            labels=clean_labels,
            components=components,
            created=crm_text_value(fields.get("created"), 64),
            updated=crm_text_value(fields.get("updated"), 64),
            resolved=crm_text_value(fields.get("resolutiondate"), 64),
            due_date=crm_text_value(fields.get("duedate"), 64),
            story_points=points if points > 0 else 0.0,
            epic_link=crm_text_value(fields.get("customfield_10014"), 96),
            sprint=jira_sprint_name(fields),
            url=f"{base_url}/browse/{quote_segment(key)}" if key else "",
            extra=jira_extra_value(data),
        )

    def _parse_project(self, data: Dict[str, Any]) -> JiraProject:
        if not isinstance(data, dict):
            data = {}
        base_url = crm_text_value(
            getattr(self.config, "base_url", ""), 2048).rstrip("/")
        key = crm_text_value(data.get("key"), 64)
        return JiraProject(
            key=key,
            name=crm_text_value(data.get("name"), 255),
            id=crm_text_value(data.get("id"), 64),
            description=crm_text_value(data.get("description"), 10000),
            project_type=crm_text_value(data.get("projectTypeKey"), 128),
            lead_name=self._nested_name(data.get("lead"), "displayName"),
            avatar_url=jira_url_value(self._nested_name(data.get("avatarUrls"), "48x48", 2048)),
            url=f"{base_url}/projects/{quote_segment(key)}" if key else "",
            issue_types=[name for name in (
                self._nested_name(t, limit=128)
                for t in jira_rows(data, "issueTypes")) if name],
            extra=jira_extra_value(data),
        )

    def _parse_user(self, data: Dict[str, Any]) -> JiraUser:
        if not isinstance(data, dict):
            data = {}
        return JiraUser(
            account_id=crm_text_value(data.get("accountId"), 255),
            display_name=crm_text_value(data.get("displayName"), 255),
            email_address=crm_text_value(data.get("emailAddress"), 320),
            # active 缺席读 True（既有口径），在场只认真 True，
            # "false" 此前真值读成活跃。
            active=data.get("active", True) is True,
            avatar_url=jira_url_value(self._nested_name(data.get("avatarUrls"), "48x48", 2048)),
            time_zone=crm_text_value(data.get("timeZone"), 128),
            extra=jira_extra_value(data),
        )

    def _parse_sprint(self, data: Dict[str, Any],
                      board_id: int = 0) -> JiraSprint:
        if not isinstance(data, dict):
            data = {}
        return JiraSprint(
            id=max(crm_int_value(data.get("id")), 0),
            name=crm_text_value(data.get("name"), 255),
            state=crm_text_value(data.get("state"), 64),
            board_id=max(crm_int_value(board_id), 0),
            start_date=crm_text_value(data.get("startDate"), 64),
            end_date=crm_text_value(data.get("endDate"), 64),
            complete_date=crm_text_value(data.get("completeDate"), 64),
            goal=crm_text_value(data.get("goal"), 2000),
            origin_board_id=max(
                crm_int_value(data.get("originBoardId")), 0),
            extra=jira_extra_value(data),
        )

    def _parse_board(self, data: Dict[str, Any]) -> JiraBoard:
        if not isinstance(data, dict):
            data = {}
        return JiraBoard(
            id=max(crm_int_value(data.get("id")), 0),
            name=crm_text_value(data.get("name"), 255),
            type=crm_text_value(data.get("type"), 64),
            project_key=self._nested_name(
                data.get("location"), "projectKey", 64),
            url=jira_url_value(data.get("self")),
            extra=jira_extra_value(data),
        )

    def _parse_comment(self, data: Dict[str, Any]) -> JiraComment:
        if not isinstance(data, dict):
            data = {}
        return JiraComment(
            id=crm_text_value(data.get("id"), 64),
            body=jira_adf_text(data.get("body")),
            author_name=self._nested_name(
                data.get("author"), "displayName"),
            author_email=self._nested_name(
                data.get("author"), "emailAddress", 320),
            created=crm_text_value(data.get("created"), 64),
            updated=crm_text_value(data.get("updated"), 64),
            extra=jira_extra_value(data),
        )

    def _parse_attachment(self, data: Dict[str, Any]) -> JiraAttachment:
        if not isinstance(data, dict):
            data = {}
        return JiraAttachment(
            id=crm_text_value(data.get("id"), 64),
            filename=crm_text_value(data.get("filename"), 255),
            size=max(crm_int_value(data.get("size")), 0),
            mime_type=crm_text_value(data.get("mimeType"), 255),
            author_name=self._nested_name(
                data.get("author"), "displayName"),
            created=crm_text_value(data.get("created"), 64),
            content_url=jira_url_value(data.get("content")),
            thumbnail_url=jira_url_value(data.get("thumbnail")),
            extra=jira_extra_value(data),
        )

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    def _text_to_adf(self, text: str) -> Dict[str, Any]:
        """
        Convert plain text to Atlassian Document Format (ADF).

        Args:
            text: Plain text string.

        Returns:
            ADF document structure.
        """
        text = jira_optional_text_or_raise(
            text, "text", 100000, multiline=True)
        return {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [
                        {"type": "text", "text": text},
                    ],
                },
            ],
        }

    # ------------------------------------------------------------------
    # Internal API helper
    # ------------------------------------------------------------------

    def _make_request(self, method: str, path: str,
                      params: Optional[Dict[str, Any]],
                      json_body: Optional[Dict[str, Any]]) -> Any:
        """Execute a single Jira API request."""
        self._check_rate_limit()
        self._mark_request()

        url = self._build_url(path)
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Jarvis-AI-OS",
        }

        # Add auth header based on auth type
        if self.config.auth_type == AuthType.BASIC_AUTH:
            username = self.config.username or ""
            password = self.config.password or ""
            credentials = f"{username}:{password}".encode("utf-8")
            encoded = base64.b64encode(credentials).decode("utf-8")
            headers["Authorization"] = f"Basic {encoded}"
        elif self.config.auth_type == AuthType.BEARER_TOKEN:
            token = self.config.access_token or self.config.api_key or ""
            headers["Authorization"] = f"Bearer {token}"
        elif self.config.auth_type == AuthType.API_KEY and self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"

        # 空 dict 照发 {}，不再因假值不发体。
        body_str = json.dumps(json_body, allow_nan=False) \
            if json_body is not None else ""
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

                if resp.status == 204:
                    return {}
                if not resp_body:
                    return {}
                return json.loads(resp_body)

        except urllib.error.HTTPError as e:
            resp_body = e.read(1024 * 1024).decode("utf-8", errors="replace")
            self._log_response(method, url, e.code, resp_body)

            if e.code == 429:
                retry_after = crm_retry_after(
                    e.headers.get("Retry-After", 10))
                self._rate_limit_hits += 1
                raise RateLimitError(
                    f"Jira rate limited, retry after {retry_after}s",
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
                f"Jira API error {e.code}: {e.reason}",
                status_code=e.code,
                response_body=resp_body,
            )
        except (RateLimitError, IntegrationError):
            raise
        except Exception as e:
            raise self._handle_error(f"Request failed: {e}")
