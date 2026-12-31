"""X 实时只读客户端（能力阶段，宪章决定 ④ 第六项）。

只读 X API v2（``https://api.x.com/2``），Bearer 鉴权。两条路：

* ``search_recent`` —— 关键词搜近期帖子（近 7 天，``GET
  /2/tweets/search/recent``）；
* ``user_timeline`` —— 指定账号时间线（先 ``GET
  /2/users/by/username/{username}`` 取 id，再 ``GET /2/users/{id}/tweets``）。

计费（X 官方价目页，2026-12-04 实查，见 docs/X.md）：2026-02-06 起
pay-per-use，无免费层。帖子读 $0.005/条、用户读 $0.010/个，按返回
资源计。每次调用都在结果里报本次预估费用（``estimated_cost_usd``），
不藏账。月读上限 300 万条，超限走 Enterprise。

诚实边界（不假装）：
- 无凭证（``JARVIS_X_BEARER_TOKEN`` 未设）→ ``XNotConfiguredError``，
  工具层回 ``not_configured``，不编数据、不静默返回空列表。
- 本模块没有任何写接口：发帖/转推/关注一律不在范围。
- 本模块不含 fixture：测试用 ``httpx.MockTransport`` 在测试文件里
  注入（``XClient(..., transport=...)``），生产代码只走真实 API。
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import httpx

API_BASE = "https://api.x.com/2"
#: X API v2 最近搜索只回近 7 天的帖子（全档搜索是另一条端点，本项不接）。
RECENT_SEARCH_WINDOW_DAYS = 7
#: 计费：帖子读 $0.005/条（按返回条数计），用户读 $0.010/个。
POST_READ_PRICE_USD = 0.005
USER_READ_PRICE_USD = 0.010
#: 环境变量：主名 JARVIS_X_BEARER_TOKEN，X_BEARER_TOKEN 仅作兼容回落。
BEARER_ENV_PRIMARY = "JARVIS_X_BEARER_TOKEN"
BEARER_ENV_FALLBACK = "X_BEARER_TOKEN"
#: 单次返回上限（X API 上限 100 条）。
MAX_RESULTS_LIMIT = 100

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{1,15}$")


class XNotConfiguredError(Exception):
    """未配 X 凭证：JARVIS_X_BEARER_TOKEN 未设。"""


class XApiError(Exception):
    """X API 调用失败（HTTP 状态 / 网络问题都包在这里，带中文原因）。"""

    def __init__(self, message: str, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class XRateLimitedError(XApiError):
    """撞上 X 速率限制（429），带建议等待秒数。"""

    def __init__(self, message: str, retry_after: float = 0.0) -> None:
        super().__init__(message, status_code=429)
        self.retry_after = retry_after


@dataclass
class XPost:
    """一条 X 帖子（结构化结果，字段齐全才算数）。"""

    id: str
    author_id: str
    author_username: str
    author_name: str
    created_at: str
    text: str

    @property
    def url(self) -> str:
        return f"https://x.com/{self.author_username}/status/{self.id}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "author": {
                "id": self.author_id,
                "username": self.author_username,
                "name": self.author_name,
            },
            "created_at": self.created_at,
            "text": self.text,
            "url": self.url,
        }


@dataclass
class XSearchResult:
    """一次只读调用的结果：帖子 + 本次预估费用（USD）。"""

    posts: List[XPost] = field(default_factory=list)
    estimated_cost_usd: float = 0.0
    live: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "live": self.live,
            "count": len(self.posts),
            "estimated_cost_usd": round(self.estimated_cost_usd, 4),
            "posts": [p.to_dict() for p in self.posts],
        }


def _clamp_max_results(max_results: Any) -> int:
    try:
        value = int(max_results)
    except (TypeError, ValueError):
        raise ValueError(f"max_results 须是 1–{MAX_RESULTS_LIMIT} 的整数，收到 {max_results!r}。")
    if not 1 <= value <= MAX_RESULTS_LIMIT:
        raise ValueError(f"max_results 须是 1–{MAX_RESULTS_LIMIT} 的整数，收到 {value}。")
    return value


def _clean_username(username: str) -> str:
    name = (username or "").strip().lstrip("@")
    if not _USERNAME_RE.match(name):
        raise ValueError(f"账号名不合法：{username!r}（X 账号名只含字母/数字/下划线，至多 15 字）。")
    return name


class XClient:
    """X API v2 只读客户端（httpx 同步；transport 可注入，供测试用）。"""

    def __init__(
        self,
        bearer_token: str,
        transport: Optional[httpx.BaseTransport] = None,
        timeout: float = 30.0,
    ) -> None:
        # bearer-check: 判定归 token_value 唯一权威——容器令牌
        # 此前 AttributeError 崩，空格/CRLF/10 万字符照存进
        # Authorization 头。垃圾一律 not_configured，不崩不发。
        from src.common.token_value import token_text_or_none

        judged = token_text_or_none(bearer_token)
        if judged is None:
            raise XNotConfiguredError(
                "未配 X 凭证：请在部署环境设 JARVIS_X_BEARER_TOKEN（X 开发者账号的 Bearer Token），"
                "接法与费用见 docs/X.md。"
            )
        self._token = judged
        self._transport = transport
        self._timeout = timeout

    @classmethod
    def from_env(
        cls,
        transport: Optional[httpx.BaseTransport] = None,
        timeout: float = 30.0,
    ) -> "XClient":
        token = os.environ.get(BEARER_ENV_PRIMARY) or os.environ.get(BEARER_ENV_FALLBACK)
        if not (token or "").strip():
            raise XNotConfiguredError(
                "未配 X 凭证：请在部署环境设 JARVIS_X_BEARER_TOKEN（X 开发者账号的 Bearer Token），"
                "接法与费用见 docs/X.md。"
            )
        return cls(token, transport=transport, timeout=timeout)

    def search_recent(self, query: str, max_results: int = 10) -> XSearchResult:
        """关键词搜近期帖子（近 7 天）。空关键词直接拒绝，不发请求。"""
        query = (query or "").strip()
        if not query:
            raise ValueError("关键词不能为空。")
        limit = _clamp_max_results(max_results)
        data = self._get(
            "/tweets/search/recent",
            {
                "query": query,
                "max_results": str(limit),
                "tweet.fields": "created_at,author_id",
                "expansions": "author_id",
                "user.fields": "username,name",
            },
        )
        posts = self._parse_posts(data)
        return XSearchResult(
            posts=posts,
            estimated_cost_usd=POST_READ_PRICE_USD * len(posts),
        )

    def user_timeline(self, username: str, max_results: int = 10) -> XSearchResult:
        """指定账号时间线（先查 id 再取帖子；两次调用的费用都计入）。"""
        name = _clean_username(username)
        limit = _clamp_max_results(max_results)
        user = self._get(f"/users/by/username/{name}", {"user.fields": "username,name"})
        user_data = user.get("data") or {}
        user_id = user_data.get("id") or ""
        if not user_id:
            raise XApiError(f"查不到账号 @{name}（X 返回无此用户）。")
        data = self._get(
            f"/users/{user_id}/tweets",
            {
                "max_results": str(limit),
                "tweet.fields": "created_at,author_id",
                "expansions": "author_id",
                "user.fields": "username,name",
            },
        )
        posts = self._parse_posts(data)
        return XSearchResult(
            posts=posts,
            estimated_cost_usd=USER_READ_PRICE_USD + POST_READ_PRICE_USD * len(posts),
        )

    def _parse_posts(self, data: Dict[str, Any]) -> List[XPost]:
        users: Dict[str, Dict[str, Any]] = {}
        includes = data.get("includes") or {}
        for user in includes.get("users") or []:
            if user.get("id"):
                users[user["id"]] = user
        posts: List[XPost] = []
        for item in data.get("data") or []:
            author_id = item.get("author_id") or ""
            author = users.get(author_id) or {}
            posts.append(
                XPost(
                    id=str(item.get("id") or ""),
                    author_id=author_id,
                    author_username=author.get("username") or "",
                    author_name=author.get("name") or "",
                    created_at=item.get("created_at") or "",
                    text=item.get("text") or "",
                )
            )
        return posts

    def _get(self, path: str, params: Dict[str, str]) -> Dict[str, Any]:
        headers = {"Authorization": f"Bearer {self._token}"}
        try:
            from src.common.http_client import httpx_client

            with httpx_client(
                self._transport,
                base_url=API_BASE,
                headers=headers,
                timeout=self._timeout,
            ) as client:
                response = client.get(path, params=params)
        except httpx.HTTPError as exc:
            raise XApiError(f"连不上 X API：{exc}。") from exc
        if response.status_code == 429:
            retry_after = response.headers.get("retry-after") or ""
            try:
                wait = float(retry_after)
            except ValueError:
                wait = 0.0
            raise XRateLimitedError(
                "X 速率限制（429）：本次调用被 X 拒收，"
                + (f"建议 {wait:g} 秒后再试。" if wait else "请稍后再试。"),
                retry_after=wait,
            )
        if response.status_code == 401:
            raise XApiError("X 凭证无效（401）：Bearer Token 不对或已吊销，请检查 JARVIS_X_BEARER_TOKEN。", status_code=401)
        if response.status_code == 403:
            raise XApiError("X 拒绝访问（403）：该端点不在你的账号权限内，或账号未获批。", status_code=403)
        if response.status_code == 404:
            raise XApiError("X 返回 404：资源不存在（账号名/端点有误）。", status_code=404)
        if response.status_code >= 400:
            raise XApiError(
                f"X API 报错（HTTP {response.status_code}）：{response.text[:200]}。",
                status_code=response.status_code,
            )
        try:
            body = response.json()
        except ValueError as exc:
            raise XApiError("X 返回的不是 JSON，无法解析。") from exc
        if not isinstance(body, dict):
            raise XApiError("X 返回结构异常（顶层不是对象）。")
        return body
