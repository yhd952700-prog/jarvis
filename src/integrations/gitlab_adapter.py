"""
GitLab Integration Adapter for Jarvis AI OS.

Provides integration with GitLab for project management, issues,
merge requests, CI/CD pipelines, repository operations, and user/group management.
Similar structure to the GitHub adapter.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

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
from src.common.path_quote import quote_segment
from src.common.page_value import page_number_or_raise, per_page_or_raise
from src.common.distill_value import secret_shaped
from src.common.gitlab_value import (
    crm_bool_or_raise, crm_date_or_raise, crm_retry_after,
    gitlab_branch_or_raise, gitlab_choice_or_raise,
    gitlab_count_value, gitlab_dict_value, gitlab_extra_clean,
    gitlab_file_path_or_raise, gitlab_file_value,
    gitlab_id_list_or_raise, gitlab_id_or_raise, gitlab_id_value,
    gitlab_labels_or_raise, gitlab_labels_value,
    gitlab_optional_id_or_raise, gitlab_optional_text_or_raise,
    gitlab_path_or_raise, gitlab_rows, gitlab_scope_or_raise,
    gitlab_branch_value, gitlab_rate_header_value,
    gitlab_search_or_raise, gitlab_sha_or_raise, gitlab_sha_value,
    gitlab_state_value, gitlab_token_value,
    gitlab_ssh_url_value, gitlab_strict_json, gitlab_text_or_raise,
    gitlab_text_value, gitlab_url_value, gitlab_usernames_value,
    gitlab_variables_or_raise,
)

_VISIBILITY = ("private", "internal", "public")
_ORDER = ("asc", "desc")
_PROJECT_SORT = ("id", "name", "path", "created_at", "updated_at",
                 "last_activity_at", "similarity")
_LIST_SORT = ("created_at", "updated_at", "priority", "due_date",
              "relative_position", "label_priority", "milestone_due",
              "popularity", "weight")
_PIPELINE_SORT = ("id", "status", "ref", "updated_at", "user_id")
_ACCESS_LEVELS = (0, 5, 10, 15, 20, 25, 30, 35, 40, 50, 60)
_MAX_BODY = 16 * 1024 * 1024


class GitlabIssueState(str, Enum):
    """GitLab issue states."""
    OPEN = "opened"
    CLOSED = "closed"
    ALL = "all"


class GitlabMRState(str, Enum):
    """GitLab merge request states."""
    OPEN = "opened"
    CLOSED = "closed"
    MERGED = "merged"
    ALL = "all"


class GitlabPipelineStatus(str, Enum):
    """GitLab CI pipeline statuses."""
    RUNNING = "running"
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELED = "canceled"
    SKIPPED = "skipped"
    CREATED = "created"
    MANUAL = "manual"
    SCHEDULED = "scheduled"
    PREPARING = "preparing"
    WAITING_FOR_RESOURCE = "waiting_for_resource"


@dataclass
class GitlabProject:
    """Represents a GitLab project."""
    id: int
    name: str
    path_with_namespace: str
    description: str = ""
    web_url: str = ""
    namespace: str = ""
    visibility: str = "private"
    default_branch: str = "main"
    ssh_url_to_repo: str = ""
    http_url_to_repo: str = ""
    star_count: int = 0
    forks_count: int = 0
    open_issues_count: int = 0
    created_at: str = ""
    last_activity_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GitlabIssue:
    """Represents a GitLab issue."""
    iid: int
    title: str
    description: str = ""
    state: str = "opened"
    web_url: str = ""
    author_username: str = ""
    author_name: str = ""
    labels: List[str] = field(default_factory=list)
    assignees: List[str] = field(default_factory=list)
    milestone: str = ""
    created_at: str = ""
    updated_at: str = ""
    closed_at: str = ""
    user_notes_count: int = 0
    project_id: int = 0
    project_path: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GitlabMergeRequest:
    """Represents a GitLab merge request."""
    iid: int
    title: str
    description: str = ""
    state: str = "opened"
    web_url: str = ""
    author_username: str = ""
    source_branch: str = ""
    target_branch: str = ""
    sha: str = ""
    merge_status: str = ""
    merged: bool = False
    merged_by: str = ""
    labels: List[str] = field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""
    merged_at: str = ""
    changes_count: str = ""
    project_id: int = 0
    project_path: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GitlabPipeline:
    """Represents a GitLab CI/CD pipeline."""
    id: int
    status: str
    ref: str = ""
    sha: str = ""
    web_url: str = ""
    source: str = ""
    created_at: str = ""
    updated_at: str = ""
    started_at: str = ""
    finished_at: str = ""
    duration: int = 0
    project_id: int = 0
    project_path: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GitlabCommit:
    """Represents a GitLab commit."""
    id: str
    short_id: str
    title: str
    message: str
    author_name: str
    author_email: str
    authored_date: str
    committed_date: str
    web_url: str = ""
    project_id: int = 0
    project_path: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GitlabUser:
    """Represents a GitLab user."""
    id: int
    username: str
    name: str = ""
    email: str = ""
    state: str = ""
    avatar_url: str = ""
    web_url: str = ""
    is_admin: bool = False
    created_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GitlabGroup:
    """Represents a GitLab group."""
    id: int
    name: str
    full_path: str
    description: str = ""
    web_url: str = ""
    visibility: str = "private"
    parent_id: int = 0
    project_count: int = 0
    member_count: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)


class GitlabAdapter(BaseIntegrationAdapter):
    """GitLab API v4 adapter; judged faces in gitlab_value."""

    def __init__(self, config: IntegrationConfig):
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        if not config.base_url:
            config.base_url = "https://gitlab.com/api/v4/"
        super().__init__(config)
        self._user_id: Optional[int] = None
        self._username: Optional[str] = None
        self._rate_limit_remaining: int = 0
        self._rate_limit_limit: int = 0

    def connect(self) -> bool:
        """Connect and validate token; empty/garbage user payload
        previously read CONNECTED (adapter-check-d)."""
        self._status = ConnectionStatus.CONNECTING
        try:
            user_data = self._api_call("GET", "user")
            user_id = gitlab_id_value(
                user_data.get("id")
                if type(user_data) is dict else None)
            username = gitlab_text_value(
                user_data.get("username")
                if type(user_data) is dict else None, 255)
            if not user_id or not username:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "GitLab user payload has no identity",
                    status_code=401)
            self._user_id = user_id
            self._username = username
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info("Connected to GitLab as %s (ID: %s)",
                              username, user_id)
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'GitLab'
    _disconnect_resets = {"_user_id": None, "_username": None,
                          "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "user_id": self._user_id,
            "username": self._username,
            "rate_limit_remaining": self._rate_limit_remaining,
            "rate_limit_limit": self._rate_limit_limit,
        })

    _probe_args = ('GET', 'user')
    _probe_key = 'id'

    # Projects ------------------------------------------------------

    def get_project(self, project_id_or_path: str) -> GitlabProject:
        data = self._api_call(
            "GET", f"projects/{gitlab_path_or_raise(project_id_or_path)}")
        return self._parse_project(data)

    def list_projects(self, owned: bool = False,
                      membership: bool = True,
                      search: Optional[str] = None,
                      sort: str = "last_activity_at",
                      order_by: str = "desc", per_page: int = 20,
                      page: int = 1,
                      visibility: Optional[str] = None
                      ) -> List[GitlabProject]:
        params: Dict[str, Any] = {
            "membership": str(crm_bool_or_raise(
                membership, "membership")).lower(),
            "sort": gitlab_choice_or_raise(sort, _PROJECT_SORT, "sort"),
            "order_by": gitlab_choice_or_raise(
                order_by, _ORDER, "order_by"),
            "per_page": per_page_or_raise(per_page, 100),
            "page": page_number_or_raise(page),
        }
        if crm_bool_or_raise(owned, "owned"):
            params["owned"] = "true"
        judged_search = gitlab_search_or_raise(search)
        if judged_search:
            params["search"] = judged_search
        if visibility is not None:
            params["visibility"] = gitlab_choice_or_raise(
                visibility, _VISIBILITY, "visibility")
        data = self._api_call("GET", "projects", params=params)
        return [self._parse_project(p) for p in gitlab_rows(data)]

    def create_project(self, name: str,
                       namespace_id: Optional[int] = None,
                       description: str = "",
                       visibility: str = "private",
                       initialize_with_readme: bool = False,
                       default_branch: str = "main") -> GitlabProject:
        payload: Dict[str, Any] = {
            "name": gitlab_text_or_raise(name, "name"),
            "description": gitlab_optional_text_or_raise(
                description, "description"),
            "visibility": gitlab_choice_or_raise(
                visibility, _VISIBILITY, "visibility"),
            "initialize_with_readme": crm_bool_or_raise(
                initialize_with_readme, "initialize_with_readme"),
            "default_branch": gitlab_branch_or_raise(
                default_branch, "default_branch"),
        }
        judged_ns = gitlab_optional_id_or_raise(
            namespace_id, "namespace_id")
        if judged_ns is not None:
            payload["namespace_id"] = judged_ns
        data = self._api_call("POST", "projects", json_body=payload)
        return self._parse_project(data)

    def delete_project(self, project_id_or_path: str) -> bool:
        return self._delete_bool(
            f"projects/{gitlab_path_or_raise(project_id_or_path)}")

    # Issues --------------------------------------------------------

    def create_issue(self, project_id_or_path: str, title: str,
                     description: str = "",
                     labels: Optional[List[str]] = None,
                     assignee_ids: Optional[List[int]] = None,
                     milestone_id: Optional[int] = None,
                     due_date: Optional[str] = None) -> GitlabIssue:
        payload: Dict[str, Any] = {
            "title": gitlab_text_or_raise(title, "title", 1000),
            "description": gitlab_optional_text_or_raise(
                description, "description"),
        }
        judged_labels = gitlab_labels_or_raise(labels)
        if judged_labels:
            payload["labels"] = judged_labels
        judged_assignees = gitlab_id_list_or_raise(
            assignee_ids, "assignee_ids")
        if judged_assignees:
            payload["assignee_ids"] = judged_assignees
        judged_milestone = gitlab_optional_id_or_raise(
            milestone_id, "milestone_id")
        if judged_milestone is not None:
            payload["milestone_id"] = judged_milestone
        if due_date is not None:
            judged_due = crm_date_or_raise(due_date, "due_date")
            if not judged_due:
                raise ValueError("invalid gitlab due_date")
            payload["due_date"] = judged_due
        data = self._api_call(
            "POST",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}/issues",
            json_body=payload)
        return self._parse_issue(data, project_id_or_path)

    def list_issues(self, project_id_or_path: str,
                    state: GitlabIssueState = GitlabIssueState.OPEN,
                    labels: Optional[List[str]] = None,
                    assignee_id: Optional[int] = None,
                    author_id: Optional[int] = None,
                    search: Optional[str] = None, sort: str = "desc",
                    order_by: str = "created_at", per_page: int = 20,
                    page: int = 1) -> List[GitlabIssue]:
        params: Dict[str, Any] = {
            "state": gitlab_choice_or_raise(
                state, ("opened", "closed", "all"), "state"),
            "sort": gitlab_choice_or_raise(sort, _ORDER, "sort"),
            "order_by": gitlab_choice_or_raise(
                order_by, _LIST_SORT, "order_by"),
            "per_page": per_page_or_raise(per_page, 100),
            "page": page_number_or_raise(page),
        }
        judged_labels = gitlab_labels_or_raise(labels)
        if judged_labels:
            params["labels"] = judged_labels
        for key, value in (("assignee_id", assignee_id),
                           ("author_id", author_id)):
            judged = gitlab_optional_id_or_raise(value, key)
            if judged is not None:
                params[key] = judged
        judged_search = gitlab_search_or_raise(search)
        if judged_search:
            params["search"] = judged_search
        data = self._api_call(
            "GET",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}/issues",
            params=params)
        return [self._parse_issue(i, project_id_or_path)
                for i in gitlab_rows(data)]

    def get_issue(self, project_id_or_path: str,
                  issue_iid: int) -> GitlabIssue:
        data = self._api_call(
            "GET",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            f"/issues/{gitlab_id_or_raise(issue_iid, 'issue_iid')}")
        return self._parse_issue(data, project_id_or_path)

    def update_issue(self, project_id_or_path: str, issue_iid: int,
                     title: Optional[str] = None,
                     description: Optional[str] = None,
                     state_event: Optional[str] = None,
                     labels: Optional[List[str]] = None,
                     assignee_ids: Optional[List[int]] = None
                     ) -> GitlabIssue:
        payload: Dict[str, Any] = {}
        if title is not None:
            payload["title"] = gitlab_text_or_raise(
                title, "title", 1000)
        if description is not None:
            payload["description"] = gitlab_optional_text_or_raise(
                description, "description")
        if state_event is not None:
            payload["state_event"] = gitlab_choice_or_raise(
                state_event, ("close", "reopen"), "state_event")
        if labels is not None:
            # gitlab-check: empty list clears labels; it was
            # refused, so labels could never be cleared.
            payload["labels"] = gitlab_labels_or_raise(
                labels, allow_empty=True) or ""
        if assignee_ids is not None:
            payload["assignee_ids"] = gitlab_id_list_or_raise(
                assignee_ids, "assignee_ids", allow_empty=True) or []
        if not payload:
            raise ValueError("invalid gitlab update: nothing to update")
        data = self._api_call(
            "PUT",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            f"/issues/{gitlab_id_or_raise(issue_iid, 'issue_iid')}",
            json_body=payload)
        return self._parse_issue(data, project_id_or_path)

    def close_issue(self, project_id_or_path: str,
                    issue_iid: int) -> GitlabIssue:
        return self.update_issue(
            project_id_or_path, issue_iid, state_event="close")

    def add_issue_note(self, project_id_or_path: str, issue_iid: int,
                       body: str, confidential: bool = False
                       ) -> Dict[str, Any]:
        payload = {
            "body": gitlab_text_or_raise(body, "body", 100000, True),
            "confidential": crm_bool_or_raise(
                confidential, "confidential"),
        }
        data = self._api_call(
            "POST",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            f"/issues/{gitlab_id_or_raise(issue_iid, 'issue_iid')}/notes",
            json_body=payload)
        return gitlab_extra_clean(data)

    # Merge requests ------------------------------------------------

    def create_merge_request(self, project_id_or_path: str, title: str,
                             source_branch: str, target_branch: str,
                             description: str = "",
                             remove_source_branch: bool = False,
                             squash: bool = False,
                             draft: bool = False) -> GitlabMergeRequest:
        payload = {
            "title": gitlab_text_or_raise(title, "title", 1000),
            "source_branch": gitlab_branch_or_raise(
                source_branch, "source_branch"),
            "target_branch": gitlab_branch_or_raise(
                target_branch, "target_branch"),
            "description": gitlab_optional_text_or_raise(
                description, "description"),
            "remove_source_branch": crm_bool_or_raise(
                remove_source_branch, "remove_source_branch"),
            "squash": crm_bool_or_raise(squash, "squash"),
            "draft": crm_bool_or_raise(draft, "draft"),
        }
        data = self._api_call(
            "POST",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            "/merge_requests",
            json_body=payload)
        return self._parse_mr(data, project_id_or_path)

    def list_merge_requests(self, project_id_or_path: str,
                            state: GitlabMRState = GitlabMRState.OPEN,
                            source_branch: Optional[str] = None,
                            target_branch: Optional[str] = None,
                            author_id: Optional[int] = None,
                            labels: Optional[List[str]] = None,
                            search: Optional[str] = None,
                            sort: str = "desc",
                            order_by: str = "created_at",
                            per_page: int = 20, page: int = 1
                            ) -> List[GitlabMergeRequest]:
        params: Dict[str, Any] = {
            "state": gitlab_choice_or_raise(
                state, ("opened", "closed", "merged", "locked", "all"),
                "state"),
            "sort": gitlab_choice_or_raise(sort, _ORDER, "sort"),
            "order_by": gitlab_choice_or_raise(
                order_by, _LIST_SORT, "order_by"),
            "per_page": per_page_or_raise(per_page, 100),
            "page": page_number_or_raise(page),
        }
        for key, value in (("source_branch", source_branch),
                           ("target_branch", target_branch)):
            if value is not None:
                params[key] = gitlab_branch_or_raise(value, key)
        judged_author = gitlab_optional_id_or_raise(
            author_id, "author_id")
        if judged_author is not None:
            params["author_id"] = judged_author
        judged_labels = gitlab_labels_or_raise(labels)
        if judged_labels:
            params["labels"] = judged_labels
        judged_search = gitlab_search_or_raise(search)
        if judged_search:
            params["search"] = judged_search
        data = self._api_call(
            "GET",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            "/merge_requests",
            params=params)
        return [self._parse_mr(mr, project_id_or_path)
                for mr in gitlab_rows(data)]

    def get_merge_request(self, project_id_or_path: str,
                          mr_iid: int) -> GitlabMergeRequest:
        data = self._api_call(
            "GET",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            f"/merge_requests/{gitlab_id_or_raise(mr_iid, 'mr_iid')}")
        return self._parse_mr(data, project_id_or_path)

    def merge_merge_request(self, project_id_or_path: str, mr_iid: int,
                            merge_commit_message: str = "",
                            squash_commit_message: str = "",
                            should_remove_source_branch: bool = False,
                            merge_when_pipeline_succeeds: bool = False
                            ) -> GitlabMergeRequest:
        payload: Dict[str, Any] = {}
        judged_merge_msg = gitlab_optional_text_or_raise(
            merge_commit_message, "merge_commit_message", 10000, True)
        if judged_merge_msg:
            payload["merge_commit_message"] = judged_merge_msg
        judged_squash_msg = gitlab_optional_text_or_raise(
            squash_commit_message, "squash_commit_message", 10000, True)
        if judged_squash_msg:
            payload["squash_commit_message"] = judged_squash_msg
        if crm_bool_or_raise(should_remove_source_branch,
                             "should_remove_source_branch"):
            payload["should_remove_source_branch"] = True
        if crm_bool_or_raise(merge_when_pipeline_succeeds,
                             "merge_when_pipeline_succeeds"):
            payload["merge_when_pipeline_succeeds"] = True
        data = self._api_call(
            "PUT",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            f"/merge_requests/{gitlab_id_or_raise(mr_iid, 'mr_iid')}/merge",
            json_body=payload)
        return self._parse_mr(data, project_id_or_path)

    def create_mr_note(self, project_id_or_path: str, mr_iid: int,
                       body: str) -> Dict[str, Any]:
        data = self._api_call(
            "POST",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            f"/merge_requests/{gitlab_id_or_raise(mr_iid, 'mr_iid')}/notes",
            json_body={"body": gitlab_text_or_raise(
                body, "body", 100000, True)})
        return gitlab_extra_clean(data)

    # Pipelines -----------------------------------------------------

    def list_pipelines(self, project_id_or_path: str,
                       status: Optional[GitlabPipelineStatus] = None,
                       ref: Optional[str] = None,
                       sha: Optional[str] = None,
                       source: Optional[str] = None,
                       username: Optional[str] = None,
                       order_by: str = "id", sort: str = "desc",
                       per_page: int = 20, page: int = 1
                       ) -> List[GitlabPipeline]:
        params: Dict[str, Any] = {
            "order_by": gitlab_choice_or_raise(
                order_by, _PIPELINE_SORT, "order_by"),
            "sort": gitlab_choice_or_raise(sort, _ORDER, "sort"),
            "per_page": per_page_or_raise(per_page, 100),
            "page": page_number_or_raise(page),
        }
        if status is not None:
            params["status"] = gitlab_choice_or_raise(
                status, tuple(s.value for s in GitlabPipelineStatus),
                "status")
        if ref is not None:
            params["ref"] = gitlab_branch_or_raise(ref, "ref")
        if sha is not None:
            params["sha"] = gitlab_sha_or_raise(sha)
        if source is not None:
            params["source"] = gitlab_choice_or_raise(
                source,
                ("push", "web", "trigger", "schedule", "api",
                 "external", "pipeline", "chat", "webide",
                 "merge_request_event", "external_pull_request_event",
                 "parent_pipeline", "ondemand_dast_scan",
                 "ondemand_dast_validation", "security_orchestration",
                 "container_registry_push"),
                "source")
        if username is not None:
            params["username"] = gitlab_text_or_raise(
                username, "username")
        data = self._api_call(
            "GET",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            "/pipelines",
            params=params)
        return [self._parse_pipeline(p, project_id_or_path)
                for p in gitlab_rows(data)]

    def get_pipeline(self, project_id_or_path: str,
                     pipeline_id: int) -> GitlabPipeline:
        data = self._api_call(
            "GET",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            f"/pipelines/{gitlab_id_or_raise(pipeline_id, 'pipeline_id')}")
        return self._parse_pipeline(data, project_id_or_path)

    def trigger_pipeline(self, project_id_or_path: str,
                         ref: str = "main",
                         variables: Optional[Dict[str, str]] = None
                         ) -> GitlabPipeline:
        payload: Dict[str, Any] = {
            "ref": gitlab_branch_or_raise(ref, "ref")}
        judged_vars = gitlab_variables_or_raise(variables)
        if judged_vars:
            payload["variables"] = judged_vars
        data = self._api_call(
            "POST",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}/pipeline",
            json_body=payload)
        return self._parse_pipeline(data, project_id_or_path)

    def _pipeline_action(self, action: str, project_id_or_path: str,
                         pipeline_id: int) -> GitlabPipeline:
        judged_action = gitlab_choice_or_raise(
            action, ("cancel", "retry"), "action")
        data = self._api_call(
            "POST",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            f"/pipelines/{gitlab_id_or_raise(pipeline_id, 'pipeline_id')}"
            f"/{quote_segment(judged_action)}")
        return self._parse_pipeline(data, project_id_or_path)

    def cancel_pipeline(self, project_id_or_path: str,
                        pipeline_id: int) -> GitlabPipeline:
        return self._pipeline_action("cancel", project_id_or_path,
                                     pipeline_id)

    def retry_pipeline(self, project_id_or_path: str,
                       pipeline_id: int) -> GitlabPipeline:
        return self._pipeline_action("retry", project_id_or_path,
                                     pipeline_id)

    def list_pipeline_jobs(self, project_id_or_path: str,
                           pipeline_id: int,
                           scope: Optional[List[str]] = None,
                           per_page: int = 20, page: int = 1
                           ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {
            "per_page": per_page_or_raise(per_page, 100),
            "page": page_number_or_raise(page)}
        judged_scope = gitlab_scope_or_raise(scope)
        if judged_scope:
            for i, item in enumerate(judged_scope):
                params[f"scope[{i}]"] = item
        data = self._api_call(
            "GET",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            f"/pipelines/{gitlab_id_or_raise(pipeline_id, 'pipeline_id')}"
            "/jobs",
            params=params)
        return [gitlab_extra_clean(row) for row in gitlab_rows(data)]

    # Repository ----------------------------------------------------

    def list_commits(self, project_id_or_path: str,
                     ref_name: Optional[str] = None,
                     path: Optional[str] = None,
                     author: Optional[str] = None,
                     since: Optional[str] = None,
                     until: Optional[str] = None,
                     all_: bool = False, per_page: int = 20,
                     page: int = 1) -> List[GitlabCommit]:
        params: Dict[str, Any] = {
            "per_page": per_page_or_raise(per_page, 100),
            "page": page_number_or_raise(page)}
        if ref_name is not None:
            params["ref_name"] = gitlab_branch_or_raise(
                ref_name, "ref_name")
        if path is not None:
            # path 参数是仓库内路径过滤，判定同文件路径但不编码
            gitlab_file_path_or_raise(path)
            params["path"] = path.strip()
        if author is not None:
            params["author"] = gitlab_text_or_raise(author, "author")
        for key, value in (("since", since), ("until", until)):
            if value is not None:
                judged = crm_date_or_raise(value, key)
                if not judged:
                    raise ValueError(f"invalid gitlab {key}")
                params[key] = judged
        if crm_bool_or_raise(all_, "all"):
            params["all"] = "true"
        data = self._api_call(
            "GET",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            "/repository/commits",
            params=params)
        return [self._parse_commit(c, project_id_or_path)
                for c in gitlab_rows(data)]

    def get_commit(self, project_id_or_path: str,
                   sha: str) -> GitlabCommit:
        data = self._api_call(
            "GET",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            f"/repository/commits/{quote_segment(gitlab_sha_or_raise(sha))}")
        return self._parse_commit(data, project_id_or_path)

    def list_branches(self, project_id_or_path: str,
                      search: Optional[str] = None,
                      per_page: int = 20, page: int = 1
                      ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {
            "per_page": per_page_or_raise(per_page, 100),
            "page": page_number_or_raise(page)}
        judged_search = gitlab_search_or_raise(search)
        if judged_search:
            params["search"] = judged_search
        data = self._api_call(
            "GET",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            "/repository/branches",
            params=params)
        return [gitlab_extra_clean(row) for row in gitlab_rows(data)]

    def get_file_contents(self, project_id_or_path: str,
                          file_path: str, ref: str = "main"
                          ) -> Dict[str, Any]:
        data = self._api_call(
            "GET",
            f"projects/{gitlab_path_or_raise(project_id_or_path)}"
            f"/repository/files/{gitlab_file_path_or_raise(file_path)}",
            params={"ref": gitlab_branch_or_raise(ref, "ref")})
        return gitlab_file_value(data)

    # Users / groups ------------------------------------------------

    def get_current_user(self) -> GitlabUser:
        return self._parse_user(self._api_call("GET", "user"))

    def get_user(self, user_id: int) -> GitlabUser:
        data = self._api_call(
            "GET", f"users/{gitlab_id_or_raise(user_id, 'user_id')}")
        return self._parse_user(data)

    def search_users(self, search: str, per_page: int = 20,
                     page: int = 1) -> List[GitlabUser]:
        data = self._api_call(
            "GET", "users",
            params={"search": gitlab_text_or_raise(search, "search"),
                    "per_page": per_page_or_raise(per_page, 100),
                    "page": page_number_or_raise(page)})
        return [self._parse_user(u) for u in gitlab_rows(data)]

    def list_groups(self, search: Optional[str] = None,
                    owned: bool = False,
                    min_access_level: Optional[int] = None,
                    per_page: int = 20, page: int = 1
                    ) -> List[GitlabGroup]:
        params: Dict[str, Any] = {
            "per_page": per_page_or_raise(per_page, 100),
            "page": page_number_or_raise(page)}
        judged_search = gitlab_search_or_raise(search)
        if judged_search:
            params["search"] = judged_search
        if crm_bool_or_raise(owned, "owned"):
            params["owned"] = "true"
        if min_access_level is not None:
            if type(min_access_level) is not int \
                    or min_access_level not in _ACCESS_LEVELS:
                raise ValueError("invalid gitlab min_access_level")
            params["min_access_level"] = min_access_level
        data = self._api_call("GET", "groups", params=params)
        return [self._parse_group(g) for g in gitlab_rows(data)]

    def get_group(self, group_id_or_path: str) -> GitlabGroup:
        data = self._api_call(
            "GET", f"groups/{gitlab_path_or_raise(group_id_or_path)}")
        return self._parse_group(data)

    def list_group_projects(self, group_id_or_path: str,
                            per_page: int = 20, page: int = 1
                            ) -> List[GitlabProject]:
        data = self._api_call(
            "GET",
            f"groups/{gitlab_path_or_raise(group_id_or_path)}/projects",
            params={"per_page": per_page_or_raise(per_page, 100),
                    "page": page_number_or_raise(page)})
        return [self._parse_project(p) for p in gitlab_rows(data)]

    # Parsing (read faces judged in gitlab_value) -------------------

    @staticmethod
    def _row(data: Any) -> Dict[str, Any]:
        return data if type(data) is dict else {}

    def _parse_project(self, data: Dict[str, Any]) -> GitlabProject:
        row = self._row(data)
        visibility = gitlab_text_value(row.get("visibility"), 32)
        return GitlabProject(
            id=gitlab_id_value(row.get("id")),
            name=gitlab_text_value(row.get("name"), 1000),
            path_with_namespace=gitlab_text_value(
                row.get("path_with_namespace"), 512),
            description=gitlab_text_value(row.get("description")),
            web_url=gitlab_url_value(row.get("web_url")),
            namespace=gitlab_text_value(
                gitlab_dict_value(row, "namespace").get("full_path"),
                512),
            visibility=visibility if visibility in _VISIBILITY
            else "private",
            default_branch=(
                gitlab_branch_value(row.get("default_branch"))
                if gitlab_text_value(row.get("default_branch"), 255)
                else "main"),
            ssh_url_to_repo=gitlab_ssh_url_value(
                row.get("ssh_url_to_repo")),
            http_url_to_repo=gitlab_url_value(
                row.get("http_url_to_repo")),
            star_count=gitlab_count_value(row.get("star_count")),
            forks_count=gitlab_count_value(row.get("forks_count")),
            open_issues_count=gitlab_count_value(
                row.get("open_issues_count")),
            created_at=gitlab_text_value(row.get("created_at"), 64),
            last_activity_at=gitlab_text_value(
                row.get("last_activity_at"), 64),
            extra=gitlab_extra_clean(row),
        )

    def _parse_issue(self, data: Dict[str, Any],
                     project_path: str) -> GitlabIssue:
        row = self._row(data)
        author = gitlab_dict_value(row, "author")
        return GitlabIssue(
            iid=gitlab_id_value(row.get("iid")),
            title=gitlab_text_value(row.get("title"), 1000),
            description=gitlab_text_value(row.get("description")),
            state=gitlab_state_value(
                row.get("state"), ("opened", "closed")),
            web_url=gitlab_url_value(row.get("web_url")),
            author_username=gitlab_text_value(
                author.get("username"), 255),
            author_name=gitlab_text_value(author.get("name"), 255),
            labels=gitlab_labels_value(row.get("labels")),
            assignees=gitlab_usernames_value(row.get("assignees")),
            milestone=gitlab_text_value(
                gitlab_dict_value(row, "milestone").get("title"), 255),
            created_at=gitlab_text_value(row.get("created_at"), 64),
            updated_at=gitlab_text_value(row.get("updated_at"), 64),
            closed_at=gitlab_text_value(row.get("closed_at"), 64),
            user_notes_count=gitlab_count_value(
                row.get("user_notes_count")),
            project_id=gitlab_id_value(row.get("project_id")),
            project_path=gitlab_text_value(project_path, 512),
            extra=gitlab_extra_clean(row),
        )

    def _parse_mr(self, data: Dict[str, Any],
                  project_path: str) -> GitlabMergeRequest:
        row = self._row(data)
        author = gitlab_dict_value(row, "author")
        state = gitlab_state_value(
            row.get("state"),
            ("opened", "closed", "merged", "locked"))
        return GitlabMergeRequest(
            iid=gitlab_id_value(row.get("iid")),
            title=gitlab_text_value(row.get("title"), 1000),
            description=gitlab_text_value(row.get("description")),
            state=state,
            web_url=gitlab_url_value(row.get("web_url")),
            author_username=gitlab_text_value(
                author.get("username"), 255),
            source_branch=gitlab_branch_value(
                row.get("source_branch")),
            target_branch=gitlab_branch_value(
                row.get("target_branch")),
            sha=gitlab_sha_value(row.get("sha")),
            merge_status=gitlab_text_value(row.get("merge_status"), 64),
            merged=state == "merged",
            merged_by=gitlab_text_value(
                gitlab_dict_value(row, "merged_by").get("username"),
                255),
            labels=gitlab_labels_value(row.get("labels")),
            created_at=gitlab_text_value(row.get("created_at"), 64),
            updated_at=gitlab_text_value(row.get("updated_at"), 64),
            merged_at=gitlab_text_value(row.get("merged_at"), 64),
            changes_count=gitlab_text_value(
                row.get("changes_count"), 32),
            project_id=gitlab_id_value(row.get("project_id")),
            project_path=gitlab_text_value(project_path, 512),
            extra=gitlab_extra_clean(row),
        )

    def _parse_pipeline(self, data: Dict[str, Any],
                        project_path: str) -> GitlabPipeline:
        row = self._row(data)
        return GitlabPipeline(
            id=gitlab_id_value(row.get("id")),
            status=gitlab_state_value(
                row.get("status"),
                tuple(s.value for s in GitlabPipelineStatus)),
            ref=gitlab_branch_value(row.get("ref")),
            sha=gitlab_sha_value(row.get("sha")),
            web_url=gitlab_url_value(row.get("web_url")),
            source=gitlab_text_value(row.get("source"), 64),
            created_at=gitlab_text_value(row.get("created_at"), 64),
            updated_at=gitlab_text_value(row.get("updated_at"), 64),
            started_at=gitlab_text_value(row.get("started_at"), 64),
            finished_at=gitlab_text_value(row.get("finished_at"), 64),
            duration=gitlab_count_value(row.get("duration")),
            project_id=gitlab_id_value(row.get("project_id")),
            project_path=gitlab_text_value(project_path, 512),
            extra=gitlab_extra_clean(row),
        )

    def _parse_commit(self, data: Dict[str, Any],
                      project_path: str) -> GitlabCommit:
        row = self._row(data)
        return GitlabCommit(
            id=gitlab_sha_value(row.get("id")),
            short_id=gitlab_sha_value(row.get("short_id")),
            title=gitlab_text_value(row.get("title"), 1000),
            message=gitlab_text_value(row.get("message")),
            author_name=gitlab_text_value(row.get("author_name"), 255),
            author_email=gitlab_text_value(row.get("author_email"), 255),
            authored_date=gitlab_text_value(
                row.get("authored_date"), 64),
            committed_date=gitlab_text_value(
                row.get("committed_date"), 64),
            web_url=gitlab_url_value(row.get("web_url")),
            project_id=gitlab_id_value(row.get("project_id")),
            project_path=gitlab_text_value(project_path, 512),
            extra=gitlab_extra_clean(row),
        )

    def _parse_user(self, data: Dict[str, Any]) -> GitlabUser:
        row = self._row(data)
        return GitlabUser(
            id=gitlab_id_value(row.get("id")),
            username=gitlab_text_value(row.get("username"), 255),
            name=gitlab_text_value(row.get("name"), 255),
            email=gitlab_text_value(row.get("email"), 255),
            state=gitlab_state_value(
                row.get("state"),
                ("active", "blocked", "deactivated", "banned",
                 "ldap_blocked")),
            avatar_url=gitlab_url_value(row.get("avatar_url")),
            web_url=gitlab_url_value(row.get("web_url")),
            is_admin=row.get("is_admin") is True,
            created_at=gitlab_text_value(row.get("created_at"), 64),
            extra=gitlab_extra_clean(row),
        )

    def _parse_group(self, data: Dict[str, Any]) -> GitlabGroup:
        row = self._row(data)
        visibility = gitlab_text_value(row.get("visibility"), 32)
        return GitlabGroup(
            id=gitlab_id_value(row.get("id")),
            name=gitlab_text_value(row.get("name"), 1000),
            full_path=gitlab_text_value(row.get("full_path"), 512),
            description=gitlab_text_value(row.get("description")),
            web_url=gitlab_url_value(row.get("web_url")),
            visibility=visibility if visibility in _VISIBILITY
            else "private",
            parent_id=gitlab_id_value(row.get("parent_id")),
            project_count=gitlab_count_value(row.get("project_count")),
            member_count=gitlab_count_value(row.get("member_count")),
            extra=gitlab_extra_clean(row),
        )

    def _encode_path(self, path: str) -> str:
        """兼容旧内部调用：判定归 gitlab_value。"""
        return gitlab_path_or_raise(path)

    # Transport -----------------------------------------------------

    def _judged_token(self) -> str:
        """发送前复判令牌形状（篡改后零发送）。"""
        token = gitlab_token_value(
            self.config.access_token or self.config.api_key or "")
        if not token:
            raise self._handle_error(
                "GitLab token is not configured", status_code=401)
        return token

    @staticmethod
    def _rate_header(headers: Any, name: str) -> Optional[int]:
        try:
            raw = headers.get(name)
        except Exception:
            return None
        return gitlab_rate_header_value(raw)

    def _make_request(self, method: str, path: str,
                      params: Optional[Dict[str, Any]],
                      json_body: Optional[Dict[str, Any]]) -> Any:
        """Execute a single API request (judged transport)."""
        self._check_rate_limit()
        token = self._judged_token()
        self._mark_request()
        url = self._build_url(path)
        headers = {
            "PRIVATE-TOKEN": token,
            "Content-Type": "application/json",
            "User-Agent": "Jarvis-AI-OS",
        }
        if json_body is not None and type(json_body) is not dict:
            raise self._handle_error("invalid GitLab request body")
        body_str = json.dumps(json_body, allow_nan=False) \
            if json_body else ""
        self._log_request(method, url, headers, body_str or params)
        try:
            import urllib.error
            import urllib.request
            from urllib.parse import urlencode

            full_url = url
            if params and method == "GET":
                full_url = f"{url}?{urlencode(params)}"
            data = body_str.encode("utf-8") \
                if body_str and method != "GET" else None
            req = urllib.request.Request(
                full_url, data=data, headers=headers, method=method)
            with credential_safe_urlopen(
                    req, timeout=self.config.timeout) as resp:
                resp_body = resp.read(_MAX_BODY + 1)
                if len(resp_body) > _MAX_BODY:
                    raise self._handle_error(
                        "GitLab response too large")
                self._log_response(
                    method, url, resp.status,
                    resp_body[:2000].decode("utf-8", errors="replace"))
                remaining = self._rate_header(
                    resp.headers, "RateLimit-Remaining")
                limit = self._rate_header(resp.headers, "RateLimit-Limit")
                if remaining is not None:
                    self._rate_limit_remaining = remaining
                if limit is not None:
                    self._rate_limit_limit = limit
                if resp.status == 204 or not resp_body:
                    return {}
                try:
                    return gitlab_strict_json(resp_body)
                except (ValueError, UnicodeDecodeError):
                    raise self._handle_error(
                        "GitLab response is not valid JSON",
                        status_code=resp.status)
        except urllib.error.HTTPError as e:
            raw = e.read(_MAX_BODY + 1) if hasattr(e, "read") else b""
            resp_body = raw[:_MAX_BODY].decode(
                "utf-8", errors="replace")
            if secret_shaped(resp_body):
                resp_body = "[redacted]"
            self._log_response(method, url, e.code, resp_body[:2000])
            if e.code == 429:
                retry_after = crm_retry_after(
                    e.headers.get("Retry-After")
                    if e.headers is not None else None, 60.0)
                self._rate_limit_hits += 1
                raise RateLimitError(
                    f"GitLab rate limited, retry after {retry_after}s",
                    retry_after=retry_after,
                    adapter_name=self.config.name)
            if e.code == 401:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "Authentication failed: invalid GitLab token",
                    status_code=401, response_body=resp_body)
            raise self._handle_error(
                f"GitLab API error {e.code}",
                status_code=e.code, response_body=resp_body)
        except (RateLimitError, IntegrationError):
            raise
        except Exception as e:
            raise self._handle_error(
                f"Request failed: {type(e).__name__}")
