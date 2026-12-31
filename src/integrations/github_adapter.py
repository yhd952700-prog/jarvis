"""
GitHub Integration Adapter for Jarvis AI OS.

Provides integration with GitHub for repository management, issues,
pull requests, code search, Actions workflows, commits, branches,
releases, and rate limiting with automatic retry.
"""

from __future__ import annotations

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
from src.common.path_quote import quote_path_segments, quote_segment
from src.common.page_value import page_number_or_raise, per_page_or_raise
from src.common import github_value as gv


class PullRequestState(str, Enum):
    """Pull request states."""
    OPEN = "open"
    CLOSED = "closed"
    ALL = "all"


class IssueState(str, Enum):
    """Issue states."""
    OPEN = "open"
    CLOSED = "closed"
    ALL = "all"


class IssueSort(str, Enum):
    """Issue sort options."""
    CREATED = "created"
    UPDATED = "updated"
    COMMENTS = "comments"


@dataclass
class GitHubIssue:
    """Represents a GitHub issue."""
    number: int
    title: str
    body: str = ""
    state: str = "open"
    html_url: str = ""
    user_login: str = ""
    labels: List[str] = field(default_factory=list)
    assignees: List[str] = field(default_factory=list)
    milestone: str = ""
    created_at: str = ""
    updated_at: str = ""
    closed_at: str = ""
    comments: int = 0
    repo: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GitHubPullRequest:
    """Represents a GitHub pull request."""
    number: int
    title: str
    body: str = ""
    state: str = "open"
    html_url: str = ""
    user_login: str = ""
    base_branch: str = ""
    head_branch: str = ""
    head_sha: str = ""
    mergeable: Optional[bool] = None
    merged: bool = False
    merged_by: str = ""
    labels: List[str] = field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""
    closed_at: str = ""
    merged_at: str = ""
    additions: int = 0
    deletions: int = 0
    changed_files: int = 0
    repo: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GitHubRepository:
    """Represents a GitHub repository."""
    name: str
    full_name: str
    description: str = ""
    html_url: str = ""
    owner: str = ""
    is_private: bool = False
    is_fork: bool = False
    default_branch: str = "main"
    language: str = ""
    stargazers_count: int = 0
    forks_count: int = 0
    open_issues_count: int = 0
    created_at: str = ""
    updated_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GitHubWorkflowRun:
    """Represents a GitHub Actions workflow run."""
    id: int
    name: str
    status: str
    conclusion: str = ""
    html_url: str = ""
    head_branch: str = ""
    head_sha: str = ""
    event: str = ""
    created_at: str = ""
    updated_at: str = ""
    run_number: int = 0
    repo: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GitHubCommit:
    """Represents a Git commit."""
    sha: str
    message: str
    author_name: str
    author_email: str
    date: str
    html_url: str = ""
    repo: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GitHubRelease:
    """Represents a GitHub release."""
    id: int
    tag_name: str
    name: str = ""
    body: str = ""
    draft: bool = False
    prerelease: bool = False
    html_url: str = ""
    author: str = ""
    created_at: str = ""
    published_at: str = ""
    repo: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


class GitHubAdapter(BaseIntegrationAdapter):
    """
    GitHub integration adapter for Jarvis AI OS.

    Supports full GitHub API v3 integration with:
    - Repository management (create, list, delete, update)
    - Issues (create, list, update, close, comment)
    - Pull requests (create, list, merge, review, comments)
    - Code search with pagination
    - GitHub Actions (trigger workflow, check status, list runs)
    - Commits, branches, tags, releases
    - Smart rate limiting with retry and backoff
    """

    def __init__(self, config: IntegrationConfig):
        """
        Initialize GitHub adapter.

        Args:
            config: Config with API token (access_token or api_key).
        """
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        if not config.base_url:
            config.base_url = "https://api.github.com/"
        config.base_url = gv.https_base(config.base_url)
        # GitHub default rate limits: 5000/hour authenticated, 60/hour unauthenticated
        if config.rate_limit_per_hour == 1000:
            config.rate_limit_per_hour = 5000
        if config.rate_limit_per_minute == 60:
            config.rate_limit_per_minute = 0  # We use per-hour limits primarily
        super().__init__(config)
        self._username: Optional[str] = None
        self._rate_limit_remaining: int = 0
        self._rate_limit_limit: int = 0
        self._rate_limit_reset: int = 0

    # ------------------------------------------------------------------
    # Base interface
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        """Connect to GitHub API and validate token."""
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to GitHub API...")

        try:
            user_data = gv.as_dict(self._api_call("GET", "user"))
            login = gv.text(user_data.get("login"), 200)
            if not login:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error("GitHub login response invalid")
            self._username = login
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info("Connected to GitHub as %s", login)
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {type(e).__name__}")

    _disconnect_label = 'GitHub'
    _disconnect_resets = {"_username": None, "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "username": self._username,
            "rate_limit_remaining": self._rate_limit_remaining,
            "rate_limit_limit": self._rate_limit_limit,
            "rate_limit_reset_timestamp": self._rate_limit_reset,
        })

    _probe_args = ('GET', 'user')
    _probe_key = 'login'

    # ------------------------------------------------------------------
    # Repository management
    # ------------------------------------------------------------------

    def get_repository(self, repo: str) -> GitHubRepository:
        """
        Get a repository by full name (owner/name).

        Args:
            repo: Full repo name, e.g. "owner/repo".

        Returns:
            GitHubRepository object.
        """
        data = self._api_call("GET", f"repos/{quote_path_segments(repo)}")
        return self._parse_repo(data)

    def list_repositories(self, user: Optional[str] = None,
                          visibility: str = "all",
                          sort: str = "updated",
                          per_page: int = 30,
                          page: int = 1) -> List[GitHubRepository]:
        """
        List repositories for the authenticated user or a specific user/org.

        Args:
            user: Username or org (None = authenticated user).
            visibility: "all", "public", "private".
            sort: "created", "updated", "pushed", "full_name".
            per_page: Results per page.
            page: Page number.

        Returns:
            List of GitHubRepository objects.
        """
        params = {"visibility": gv.choice(visibility, ("all", "public", "private"), "visibility"),
                  "sort": gv.choice(sort, ("created", "updated", "pushed", "full_name"), "sort"),
                  "per_page": per_page_or_raise(per_page, 100), "page": page_number_or_raise(page)}
        if user is not None:
            path = f"users/{quote_segment(gv.req_text(user, 'user', 200))}/repos"
        else:
            path = "user/repos"

        data = self._api_call("GET", path, params=params)
        return [self._parse_repo(r) for r in gv.as_list(data)]

    def create_repository(self, name: str,
                          description: str = "",
                          private: bool = True,
                          auto_init: bool = False,
                          gitignore_template: str = "",
                          org: Optional[str] = None) -> GitHubRepository:
        """Create a new repository."""
        payload: Dict[str, Any] = {
            "name": gv.req_text(name, "name", 200),
            "description": gv.opt_text(description, "description", 2000, allow_newline=True) or "",
            "private": gv.flag(private, "private"),
            "auto_init": gv.flag(auto_init, "auto_init"),
        }
        if gitignore_template:
            payload["gitignore_template"] = gv.req_text(gitignore_template, "gitignore_template", 200)
        path = f"orgs/{quote_segment(gv.req_text(org, 'org', 200))}/repos" if org is not None else "user/repos"
        data = self._api_call("POST", path, json_body=payload)
        return self._parse_repo(data)

    def delete_repository(self, repo: str) -> bool:
        """Delete a repository. Returns True on success."""
        return self._delete_bool(f"repos/{quote_path_segments(repo)}")

    # ------------------------------------------------------------------
    # Issues
    # ------------------------------------------------------------------

    def create_issue(self, repo: str, title: str, body: str = "",
                     labels: Optional[List[str]] = None,
                     assignees: Optional[List[str]] = None,
                     milestone: Optional[int] = None) -> GitHubIssue:
        """Create a new issue."""
        payload: Dict[str, Any] = {"title": gv.req_text(title, "title", 1000),
                                   "body": gv.opt_text(body, "body", 100000, allow_newline=True) or ""}
        labels = gv.str_list(labels, "labels")
        assignees = gv.str_list(assignees, "assignees")
        if labels:
            payload["labels"] = labels
        if assignees:
            payload["assignees"] = assignees
        if milestone is not None:
            payload["milestone"] = gv.req_int(milestone, "milestone")

        data = self._api_call("POST", f"repos/{quote_path_segments(repo)}/issues", json_body=payload)
        return self._parse_issue(data, repo)

    def list_issues(self, repo: str,
                    state: IssueState = IssueState.OPEN,
                    labels: Optional[List[str]] = None,
                    sort: IssueSort = IssueSort.CREATED,
                    direction: str = "desc",
                    per_page: int = 30,
                    page: int = 1,
                    assignee: Optional[str] = None,
                    creator: Optional[str] = None) -> List[GitHubIssue]:
        """List issues in a repository."""
        params: Dict[str, Any] = {
            "state": gv.enum_value(state, ("open", "closed", "all"), "state"),
            "sort": gv.enum_value(sort, ("created", "updated", "comments"), "sort"),
            "direction": gv.choice(direction, ("asc", "desc"), "direction"),
            "per_page": per_page_or_raise(per_page, 100),
            "page": page_number_or_raise(page),
        }
        labels = gv.str_list(labels, "labels")
        if labels:
            params["labels"] = ",".join(labels)
        if assignee is not None:
            params["assignee"] = gv.req_text(assignee, "assignee", 200)
        if creator is not None:
            params["creator"] = gv.req_text(creator, "creator", 200)

        data = self._api_call("GET", f"repos/{quote_path_segments(repo)}/issues", params=params)
        # Filter out pull requests (GitHub API includes PRs in issues endpoint)
        issues = [i for i in gv.as_list(data) if type(i) is dict and "pull_request" not in i]
        return [self._parse_issue(i, repo) for i in issues]

    def get_issue(self, repo: str, issue_number: int) -> GitHubIssue:
        """Get a specific issue."""
        data = self._api_call("GET", f"repos/{quote_path_segments(repo)}/issues/{quote_segment(issue_number)}")
        return self._parse_issue(data, repo)

    def update_issue(self, repo: str, issue_number: int,
                     title: Optional[str] = None,
                     body: Optional[str] = None,
                     state: Optional[str] = None,
                     labels: Optional[List[str]] = None,
                     assignees: Optional[List[str]] = None) -> GitHubIssue:
        """Update an issue."""
        payload: Dict[str, Any] = {}
        if title is not None:
            payload["title"] = gv.req_text(title, "title", 1000)
        if body is not None:
            payload["body"] = gv.opt_text(body, "body", 100000, allow_newline=True)
        if state is not None:
            payload["state"] = gv.choice(state, ("open", "closed"), "state")
        if labels is not None:
            payload["labels"] = gv.str_list(labels, "labels")
        if assignees is not None:
            payload["assignees"] = gv.str_list(assignees, "assignees")

        data = self._api_call(
            "PATCH", f"repos/{quote_path_segments(repo)}/issues/{quote_segment(issue_number)}", json_body=payload,
        )
        return self._parse_issue(data, repo)

    def close_issue(self, repo: str, issue_number: int) -> GitHubIssue:
        """Close an issue."""
        return self.update_issue(repo, issue_number, state="closed")

    def add_issue_comment(self, repo: str, issue_number: int,
                          body: str) -> Dict[str, Any]:
        """Add a comment to an issue or PR."""
        return self._api_call(
            "POST",
            f"repos/{quote_path_segments(repo)}/issues/{quote_segment(issue_number)}/comments",
            json_body={"body": gv.req_text(body, "body", 100000, allow_newline=True)},
        )

    def search_issues(self, query: str,
                      sort: str = "created",
                      order: str = "desc",
                      per_page: int = 30,
                      page: int = 1) -> Tuple[List[GitHubIssue], int]:
        """
        Search issues across GitHub.

        Args:
            query: GitHub search query string.
            sort: Sort field.
            order: "asc" or "desc".
            per_page: Results per page.
            page: Page number.

        Returns:
            Tuple of (issues list, total count).
        """
        params = {"q": gv.req_text(query, "query", 1000), "sort": gv.choice(sort, ("created", "updated", "comments"), "sort"), "order": gv.choice(order, ("asc", "desc"), "order"),
                  "per_page": per_page_or_raise(per_page, 100), "page": page_number_or_raise(page)}
        data = self._api_call("GET", "search/issues", params=params)
        data = gv.as_dict(data)
        issues = [self._parse_issue(i, gv.repo_from_url(gv.as_dict(i).get("repository_url")))
                  for i in gv.as_list(data.get("items"))]
        return issues, gv.count(data.get("total_count"))

    # ------------------------------------------------------------------
    # Pull requests
    # ------------------------------------------------------------------

    def create_pull_request(self, repo: str, title: str,
                            head: str, base: str,
                            body: str = "",
                            draft: bool = False) -> GitHubPullRequest:
        """
        Create a new pull request.

        Args:
            repo: Repository name (owner/repo).
            title: PR title.
            head: Branch name with changes.
            base: Target branch.
            body: PR description.
            draft: Whether to create as draft.

        Returns:
            GitHubPullRequest object.
        """
        payload = {
            "title": gv.req_text(title, "title", 1000),
            "head": gv.req_text(head, "head", 500),
            "base": gv.req_text(base, "base", 500),
            "body": gv.opt_text(body, "body", 100000, allow_newline=True) or "",
            "draft": gv.flag(draft, "draft"),
        }
        data = self._api_call("POST", f"repos/{quote_path_segments(repo)}/pulls", json_body=payload)
        return self._parse_pr(data, repo)

    def list_pull_requests(self, repo: str,
                           state: PullRequestState = PullRequestState.OPEN,
                           head: Optional[str] = None,
                           base: Optional[str] = None,
                           sort: str = "created",
                           direction: str = "desc",
                           per_page: int = 30,
                           page: int = 1) -> List[GitHubPullRequest]:
        """List pull requests."""
        params: Dict[str, Any] = {
            "state": gv.enum_value(state, ("open", "closed", "all"), "state"),
            "sort": gv.choice(sort, ("created", "updated", "popularity", "long-running"), "sort"),
            "direction": gv.choice(direction, ("asc", "desc"), "direction"),
            "per_page": per_page_or_raise(per_page, 100),
            "page": page_number_or_raise(page),
        }
        if head is not None:
            params["head"] = gv.req_text(head, "head", 500)
        if base is not None:
            params["base"] = gv.req_text(base, "base", 500)

        data = self._api_call("GET", f"repos/{quote_path_segments(repo)}/pulls", params=params)
        return [self._parse_pr(pr, repo) for pr in gv.as_list(data)]

    def get_pull_request(self, repo: str, pr_number: int) -> GitHubPullRequest:
        """Get a specific pull request."""
        data = self._api_call("GET", f"repos/{quote_path_segments(repo)}/pulls/{quote_segment(pr_number)}")
        return self._parse_pr(data, repo)

    def merge_pull_request(self, repo: str, pr_number: int,
                           merge_method: str = "merge",
                           commit_title: str = "",
                           commit_message: str = "") -> Dict[str, Any]:
        """
        Merge a pull request.

        Args:
            repo: Repository name.
            pr_number: PR number.
            merge_method: "merge", "squash", or "rebase".
            commit_title: Title for the merge commit.
            commit_message: Message for the merge commit.

        Returns:
            Merge result data.
        """
        payload: Dict[str, Any] = {"merge_method": gv.choice(merge_method, ("merge", "squash", "rebase"), "merge_method")}
        if commit_title:
            payload["commit_title"] = gv.req_text(commit_title, "commit_title", 1000)
        if commit_message:
            payload["commit_message"] = gv.req_text(commit_message, "commit_message", 10000, allow_newline=True)

        return self._api_call(
            "PUT", f"repos/{quote_path_segments(repo)}/pulls/{quote_segment(pr_number)}/merge", json_body=payload,
        )

    def create_pr_review(self, repo: str, pr_number: int,
                         event: str = "COMMENT",
                         body: str = "",
                         comments: Optional[List[Dict[str, Any]]] = None
                         ) -> Dict[str, Any]:
        """
        Create a review on a pull request.

        Args:
            repo: Repository name.
            pr_number: PR number.
            event: "APPROVE", "REQUEST_CHANGES", "COMMENT", or "PENDING".
            body: Review body text.
            comments: Optional list of line comments.

        Returns:
            Review data.
        """
        payload: Dict[str, Any] = {"event": gv.choice(event, ("APPROVE", "REQUEST_CHANGES", "COMMENT", "PENDING"), "event"),
                                   "body": gv.opt_text(body, "body", 100000, allow_newline=True) or ""}
        if comments is not None:
            if type(comments) is not list or len(comments) > 100 or any(type(c) is not dict for c in comments):
                raise ValueError("invalid comments")
            payload["comments"] = comments
        return self._api_call(
            "POST", f"repos/{quote_path_segments(repo)}/pulls/{quote_segment(pr_number)}/reviews", json_body=payload,
        )

    # ------------------------------------------------------------------
    # Code search
    # ------------------------------------------------------------------

    def search_code(self, query: str,
                    per_page: int = 30,
                    page: int = 1,
                    sort: str = "indexed",
                    order: str = "desc") -> Tuple[List[Dict[str, Any]], int]:
        """
        Search code on GitHub.

        Args:
            query: Code search query.
            per_page: Results per page.
            page: Page number.
            sort: Sort field.
            order: "asc" or "desc".

        Returns:
            Tuple of (results list, total count).
        """
        params = {"q": gv.req_text(query, "query", 1000), "per_page": per_page_or_raise(per_page, 100), "page": page_number_or_raise(page),
                  "sort": gv.choice(sort, ("indexed",), "sort"), "order": gv.choice(order, ("asc", "desc"), "order")}
        data = gv.as_dict(self._api_call("GET", "search/code", params=params))
        return gv.as_list(data.get("items")), gv.count(data.get("total_count"))

    # ------------------------------------------------------------------
    # GitHub Actions
    # ------------------------------------------------------------------

    def trigger_workflow(self, repo: str, workflow_id: str,
                         ref: str = "main",
                         inputs: Optional[Dict[str, str]] = None) -> bool:
        """
        Trigger a GitHub Actions workflow run.

        Args:
            repo: Repository name.
            workflow_id: Workflow filename or ID.
            ref: Branch or tag to run on.
            inputs: Optional workflow inputs.

        Returns:
            True if workflow was triggered successfully.
        """
        payload: Dict[str, Any] = {"ref": gv.req_text(ref, "ref", 500)}
        if inputs is not None:
            if type(inputs) is not dict or len(inputs) > 25:
                raise ValueError("invalid inputs")
            payload["inputs"] = {
                gv.req_text(k, "input name", 200): gv.req_text(
                    v, "input value", 2000, allow_newline=True)
                for k, v in inputs.items()}

        return self._call_bool(
            "POST",
            f"repos/{quote_path_segments(repo)}/actions/workflows/{quote_segment(workflow_id)}/dispatches",
            json_body=payload,
        )

    def list_workflow_runs(self, repo: str,
                           status: Optional[str] = None,
                           branch: Optional[str] = None,
                           per_page: int = 30,
                           page: int = 1) -> Tuple[List[GitHubWorkflowRun], int]:
        """List workflow runs for a repository."""
        params: Dict[str, Any] = {"per_page": per_page_or_raise(per_page, 100), "page": page_number_or_raise(page)}
        if status is not None:
            params["status"] = gv.req_text(status, "status", 100)
        if branch is not None:
            params["branch"] = gv.req_text(branch, "branch", 500)

        data = self._api_call(
            "GET", f"repos/{quote_path_segments(repo)}/actions/runs", params=params,
        )
        data = gv.as_dict(data)
        runs = [self._parse_workflow_run(r, repo) for r in gv.as_list(data.get("workflow_runs"))]
        return runs, gv.count(data.get("total_count"))

    def get_workflow_run(self, repo: str, run_id: int) -> GitHubWorkflowRun:
        """Get a specific workflow run."""
        data = self._api_call("GET", f"repos/{quote_path_segments(repo)}/actions/runs/{quote_segment(run_id)}")
        return self._parse_workflow_run(data, repo)

    def cancel_workflow_run(self, repo: str, run_id: int) -> bool:
        """Cancel a workflow run. Returns True on success."""
        return self._call_bool(
            "POST", f"repos/{quote_path_segments(repo)}/actions/runs/{quote_segment(run_id)}/cancel")

    # ------------------------------------------------------------------
    # Commits, branches, releases
    # ------------------------------------------------------------------

    def list_commits(self, repo: str,
                     branch: Optional[str] = None,
                     path: Optional[str] = None,
                     author: Optional[str] = None,
                     since: Optional[str] = None,
                     until: Optional[str] = None,
                     per_page: int = 30,
                     page: int = 1) -> List[GitHubCommit]:
        """List commits in a repository."""
        params: Dict[str, Any] = {"per_page": per_page_or_raise(per_page, 100), "page": page_number_or_raise(page)}
        if branch is not None:
            params["sha"] = gv.req_text(branch, "branch", 1000)
        if path is not None:
            params["path"] = gv.req_text(path, "path", 1000)
        if author is not None:
            params["author"] = gv.req_text(author, "author", 1000)
        if since is not None:
            params["since"] = gv.req_text(since, "since", 1000)
        if until is not None:
            params["until"] = gv.req_text(until, "until", 1000)

        data = self._api_call("GET", f"repos/{quote_path_segments(repo)}/commits", params=params)
        return [self._parse_commit(c, repo) for c in gv.as_list(data)]

    def get_commit(self, repo: str, sha: str) -> GitHubCommit:
        """Get a specific commit."""
        data = self._api_call("GET", f"repos/{quote_path_segments(repo)}/commits/{quote_segment(sha)}")
        return self._parse_commit(data, repo)

    def list_branches(self, repo: str,
                      per_page: int = 30,
                      page: int = 1) -> List[Dict[str, Any]]:
        """List branches in a repository."""
        return gv.as_list(self._api_call(
            "GET", f"repos/{quote_path_segments(repo)}/branches",
            params={"per_page": per_page_or_raise(per_page, 100), "page": page_number_or_raise(page)},
        ))

    def get_branch(self, repo: str, branch: str) -> Dict[str, Any]:
        """Get a specific branch."""
        return self._api_call("GET", f"repos/{quote_path_segments(repo)}/branches/{quote_segment(branch)}")

    def list_releases(self, repo: str,
                      per_page: int = 30,
                      page: int = 1) -> List[GitHubRelease]:
        """List releases for a repository."""
        data = self._api_call(
            "GET", f"repos/{quote_path_segments(repo)}/releases",
            params={"per_page": per_page_or_raise(per_page, 100), "page": page_number_or_raise(page)},
        )
        return [self._parse_release(r, repo) for r in gv.as_list(data)]

    def create_release(self, repo: str, tag_name: str,
                       name: str = "",
                       body: str = "",
                       target_commitish: str = "main",
                       draft: bool = False,
                       prerelease: bool = False) -> GitHubRelease:
        """Create a new release."""
        payload = {
            "tag_name": gv.req_text(tag_name, "tag_name", 500),
            "name": gv.opt_text(name, "name", 1000) or "",
            "body": gv.opt_text(body, "body", 100000, allow_newline=True) or "",
            "target_commitish": gv.req_text(target_commitish, "target_commitish", 500),
            "draft": gv.flag(draft, "draft"),
            "prerelease": gv.flag(prerelease, "prerelease"),
        }
        data = self._api_call("POST", f"repos/{quote_path_segments(repo)}/releases", json_body=payload)
        return self._parse_release(data, repo)

    # ------------------------------------------------------------------
    # Parsing helpers
    # ------------------------------------------------------------------

    def _parse_repo(self, data: Dict[str, Any]) -> GitHubRepository:
        d = gv.as_dict(data)
        return GitHubRepository(
            name=gv.text(d.get("name"), 500), full_name=gv.text(d.get("full_name"), 500),
            description=gv.text(d.get("description"), 5000, allow_newline=True),
            html_url=gv.text(d.get("html_url"), 2000),
            owner=gv.nested_text(d, "owner", "login"),
            is_private=gv.parsed_flag(d.get("private")), is_fork=gv.parsed_flag(d.get("fork")),
            default_branch=gv.text(d.get("default_branch"), 500) or "main",
            language=gv.text(d.get("language"), 200),
            stargazers_count=gv.count(d.get("stargazers_count")),
            forks_count=gv.count(d.get("forks_count")),
            open_issues_count=gv.count(d.get("open_issues_count")),
            created_at=gv.text(d.get("created_at"), 100),
            updated_at=gv.text(d.get("updated_at"), 100), extra=gv.extra(d))

    def _parse_issue(self, data: Dict[str, Any], repo: str) -> GitHubIssue:
        d = gv.as_dict(data)
        return GitHubIssue(
            number=gv.count(d.get("number")), title=gv.text(d.get("title"), 2000),
            body=gv.text(d.get("body"), 100000, allow_newline=True),
            state=gv.text(d.get("state"), 100), html_url=gv.text(d.get("html_url"), 2000),
            user_login=gv.nested_text(d, "user", "login"),
            labels=gv.names(d, "labels", "name"), assignees=gv.names(d, "assignees", "login"),
            milestone=gv.nested_text(d, "milestone", "title"),
            created_at=gv.text(d.get("created_at"), 100),
            updated_at=gv.text(d.get("updated_at"), 100),
            closed_at=gv.text(d.get("closed_at"), 100),
            comments=gv.count(d.get("comments")), repo=gv.text(repo, 500), extra=gv.extra(d))

    def _parse_pr(self, data: Dict[str, Any], repo: str) -> GitHubPullRequest:
        d = gv.as_dict(data)
        return GitHubPullRequest(
            number=gv.count(d.get("number")), title=gv.text(d.get("title"), 2000),
            body=gv.text(d.get("body"), 100000, allow_newline=True),
            state=gv.text(d.get("state"), 100), html_url=gv.text(d.get("html_url"), 2000),
            user_login=gv.nested_text(d, "user", "login"),
            base_branch=gv.nested_text(d, "base", "ref"),
            head_branch=gv.nested_text(d, "head", "ref"),
            head_sha=gv.nested_text(d, "head", "sha"),
            mergeable=gv.parsed_opt_flag(d.get("mergeable")),
            merged=gv.parsed_flag(d.get("merged")),
            merged_by=gv.nested_text(d, "merged_by", "login"),
            labels=gv.names(d, "labels", "name"),
            created_at=gv.text(d.get("created_at"), 100),
            updated_at=gv.text(d.get("updated_at"), 100),
            closed_at=gv.text(d.get("closed_at"), 100),
            merged_at=gv.text(d.get("merged_at"), 100),
            additions=gv.count(d.get("additions")), deletions=gv.count(d.get("deletions")),
            changed_files=gv.count(d.get("changed_files")),
            repo=gv.text(repo, 500), extra=gv.extra(d))

    def _parse_workflow_run(self, data: Dict[str, Any], repo: str) -> GitHubWorkflowRun:
        d = gv.as_dict(data)
        return GitHubWorkflowRun(
            id=gv.count(d.get("id")), name=gv.text(d.get("name"), 1000),
            status=gv.text(d.get("status"), 100), conclusion=gv.text(d.get("conclusion"), 100),
            html_url=gv.text(d.get("html_url"), 2000),
            head_branch=gv.text(d.get("head_branch"), 500),
            head_sha=gv.text(d.get("head_sha"), 200), event=gv.text(d.get("event"), 200),
            created_at=gv.text(d.get("created_at"), 100),
            updated_at=gv.text(d.get("updated_at"), 100),
            run_number=gv.count(d.get("run_number")), repo=gv.text(repo, 500), extra=gv.extra(d))

    def _parse_commit(self, data: Dict[str, Any], repo: str) -> GitHubCommit:
        d = gv.as_dict(data)
        commit = gv.as_dict(d.get("commit"))
        author = gv.as_dict(commit.get("author"))
        return GitHubCommit(
            sha=gv.text(d.get("sha"), 200),
            message=gv.text(commit.get("message"), 10000, allow_newline=True),
            author_name=gv.text(author.get("name"), 500),
            author_email=gv.text(author.get("email"), 500),
            date=gv.text(author.get("date"), 100),
            html_url=gv.text(d.get("html_url"), 2000), repo=gv.text(repo, 500), extra=gv.extra(d))

    def _parse_release(self, data: Dict[str, Any], repo: str) -> GitHubRelease:
        d = gv.as_dict(data)
        return GitHubRelease(
            id=gv.count(d.get("id")), tag_name=gv.text(d.get("tag_name"), 500),
            name=gv.text(d.get("name"), 1000),
            body=gv.text(d.get("body"), 100000, allow_newline=True),
            draft=gv.parsed_flag(d.get("draft")), prerelease=gv.parsed_flag(d.get("prerelease")),
            html_url=gv.text(d.get("html_url"), 2000),
            author=gv.nested_text(d, "author", "login"),
            created_at=gv.text(d.get("created_at"), 100),
            published_at=gv.text(d.get("published_at"), 100),
            repo=gv.text(repo, 500), extra=gv.extra(d))

    # ------------------------------------------------------------------
    # Internal API helper with retry logic
    # ------------------------------------------------------------------

    def _make_request(self, method: str, path: str,
                      params: Optional[Dict[str, Any]],
                      json_body: Optional[Dict[str, Any]]) -> Any:
        """Execute a single API request."""
        self._check_rate_limit()
        self._mark_request()

        url = self._build_url(path)
        token = self.config.access_token or self.config.api_key or ""
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github.v3+json",
            "Content-Type": "application/json",
            "User-Agent": "Jarvis-AI-OS",
            "X-GitHub-Api-Version": "2022-11-28",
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
                resp_body = resp.read(16 * 1024 * 1024 + 1).decode("utf-8", errors="replace")
                self._log_response(method, url, resp.status, resp_body)

                # Track rate limit headers
                remaining = resp.headers.get("X-RateLimit-Remaining")
                limit = resp.headers.get("X-RateLimit-Limit")
                reset = resp.headers.get("X-RateLimit-Reset")
                for _v, _attr in ((remaining, "_rate_limit_remaining"),
                                  (limit, "_rate_limit_limit"), (reset, "_rate_limit_reset")):
                    _n = gv.header_int(_v)
                    if _n is not None:
                        setattr(self, _attr, _n)

                if resp.status == 204 or not resp_body:
                    return {}
                if len(resp_body) > 16 * 1024 * 1024:
                    raise self._handle_error("GitHub response too large")
                return json.loads(resp_body)

        except urllib.error.HTTPError as e:
            resp_body = e.read(1024 * 1024).decode("utf-8", errors="replace")
            self._log_response(method, url, e.code, resp_body)

            # Update rate limit info from error response
            remaining = e.headers.get("X-RateLimit-Remaining")
            reset = e.headers.get("X-RateLimit-Reset")
            for _v, _attr in ((remaining, "_rate_limit_remaining"), (reset, "_rate_limit_reset")):
                _n = gv.header_int(_v)
                if _n is not None:
                    setattr(self, _attr, _n)

            if e.code == 403 and remaining == "0":
                reset_time = gv.header_int(reset) or time.time() + 60
                retry_after = max(reset_time - time.time(), 1)
                self._rate_limit_hits += 1
                raise RateLimitError(
                    f"GitHub rate limit exceeded, resets in {retry_after:.0f}s",
                    retry_after=retry_after,
                    adapter_name=self.config.name,
                )

            if e.code == 429:
                retry_after = min(max(float(gv.header_int(e.headers.get("Retry-After")) or 60), 1), 3600)
                self._rate_limit_hits += 1
                raise RateLimitError(
                    f"GitHub secondary rate limit, retry after {retry_after}s",
                    retry_after=retry_after,
                    adapter_name=self.config.name,
                )

            if e.code == 401:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "Authentication failed: invalid GitHub token",
                    status_code=401,
                    response_body=resp_body,
                )

            raise self._handle_error(
                f"GitHub API error {e.code}",
                status_code=e.code,
                response_body=resp_body,
            )
        except (RateLimitError, IntegrationError):
            raise
        except Exception as e:
            raise self._handle_error(f"Request failed: {type(e).__name__}")
