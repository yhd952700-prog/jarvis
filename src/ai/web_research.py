"""Read-only live web research for time-sensitive questions.

Why this exists
---------------
``network_bus`` used to be answered entirely from the model's own weights, so a
question like "今天有什么值得关注的 AI 开源项目" could only ever get a labelled
"未接入实时联网检索" answer. That is honest, but it is not useful. This module
adds a **read-only** retrieval path built on public, key-free endpoints:

* ddgs (MIT metasearch library) — general web results aggregated from
  public search engines (Bing/Brave/DuckDuckGo/…), no API key, no server;
* Hacker News (Algolia) — real stories with real timestamps and links;
* GitHub Search — real repositories with real URLs, stars and update dates;
* arXiv — real preprints with real submission dates.

Hard rules encoded here:

1. **Never invent.** A source without a URL is dropped, not patched. If every
   provider fails, the caller gets an explicit failure reason and falls back to
   the old model-knowledge answer.
2. **Failures are isolated.** Each provider has its own deadline and its own
   error. One blocked/slow provider never fails the task, let alone the goal.
3. **No secrets in logs.** Only the query, the provider names and a sanitised
   error class are recorded. Response bodies and headers are never logged.
4. **Replaceable.** Providers live in ``PROVIDERS``; callers/tests can inject
   their own with ``search(..., providers=[...])`` or ``register_provider``.
"""
from __future__ import annotations

import json
import logging
import os
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import (
    ThreadPoolExecutor,
    TimeoutError as FutureTimeout,
    as_completed,
)
from dataclasses import dataclass, field

from src.common.as_dict import AsDictMixin
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

from . import audit as _audit
from ..common.atomic_write import atomic_write_text, read_text_with_retry
from src.common.iso_time import parse_iso_datetime
from src.common.redirect_guard import CredentialSafeRedirectHandler
from src.common.xml_parse import XmlParseError, parse_xml
from src.common import research_value as _rv

logger = logging.getLogger("jarvis.ai.web_research")

ENABLE_ENV = "JARVIS_WEB_RESEARCH"
PROVIDERS_ENV = "JARVIS_WEB_RESEARCH_PROVIDERS"
TIMEOUT_ENV = "JARVIS_WEB_RESEARCH_TIMEOUT_SECONDS"
#: 界面开关的落盘位置（与 ``JARVIS_WEB_RESEARCH`` 环境变量相互独立：
#: 环境变量显式设置了值就以它为准，没设置才读这里的用户选择）。
SETTINGS_FILE_ENV = "JARVIS_PRIVACY_SETTINGS_FILE"
_DEFAULT_SETTINGS_PATH = Path(__file__).resolve().parents[2] / "data" / "privacy_settings.json"

#: 每个提供者对外连接的域名 —— 开启前要如实告诉用户"词会发到哪三个站点"。
PROVIDER_HOSTS: Dict[str, str] = {
    "ddgs": "html.duckduckgo.com、www.bing.com、search.brave.com",
    "hackernews": "hn.algolia.com",
    "github": "api.github.com",
    "arxiv": "export.arxiv.org",
}

DEFAULT_PROVIDERS = ("ddgs", "hackernews", "github", "arxiv")
DEFAULT_TIMEOUT_SECONDS = 8.0
MAX_SOURCES = 12
_USER_AGENT = "JarvisAIOS/1.0 (read-only research)"


#: Deterministic Chinese -> English hints. These public endpoints index English
#: content far better, and we deliberately avoid an extra model round-trip for
#: something this mechanical (it would also make the live path depend on the
#: very model that might be down).
_CJK_HINTS: Sequence[tuple[str, str]] = (
    ("人工智能", "AI"),
    ("机器学习", "machine learning"),
    ("深度学习", "deep learning"),
    ("大模型", "LLM"),
    ("开源", "open source"),
    ("项目", "project"),
    ("芯片", "chip"),
    ("论文", "paper"),
    ("智能体", "agent"),
    ("框架", "framework"),
    ("工具", "tool"),
    ("发布", "release"),
    ("模型", "model"),
    # Time words carry no search value: the time window is applied structurally.
    ("值得关注", ""),
    ("今天", ""),
    ("今日", ""),
    ("最新", ""),
    ("最近", ""),
    ("近期", ""),
    ("本周", ""),
    ("这周", ""),
    ("帮我查一下", ""),
    ("查一下", ""),
)

_TIME_SENSITIVE = (
    "今天", "今日", "最新", "最近", "近期", "本周", "这周",
    "today", "latest", "recent", "this week", "new ",
)


@dataclass(frozen=True)
class SourceItem(AsDictMixin):
    """One real, citable web source."""

    title: str
    url: str
    site: str
    published_at: str = ""
    snippet: str = ""


@dataclass
class ResearchReport:
    """Outcome of one read-only search. Never raised, always returned."""

    query: str
    search_phrase: str
    fetched_at: str
    sources: List[SourceItem] = field(default_factory=list)
    providers: List[str] = field(default_factory=list)
    ok: bool = False
    error: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query,
            "search_phrase": self.search_phrase,
            "fetched_at": self.fetched_at,
            "providers": list(self.providers),
            "ok": self.ok,
            "error": self.error,
            "sources": [item.as_dict() for item in self.sources],
        }


# --------------------------------------------------------------------- config
def _settings_path() -> Path:
    from ..common.data_paths import resolve_store_path

    return Path(
        resolve_store_path(
            "privacy_settings.json",
            _DEFAULT_SETTINGS_PATH,
            env_var=SETTINGS_FILE_ENV,
        )
    )


def _read_settings() -> Dict[str, Any]:
    """读取本地偏好文件。缺失/损坏按默认（开启）处理，见 enabled()。

    settings-check-e: bounded judged document + known keys
    only -- duplicate keys last-wins flipped the stored off
    back on, an unbounded file was read whole, and unknown
    secret keys rode every toggle rewrite."""
    try:
        path = _settings_path()
        if path.stat().st_size > 1_048_576:
            return {}
        text = read_text_with_retry(path)
    except (FileNotFoundError, OSError, ValueError):
        return {}
    from src.common.settings_value import (
        judged_privacy_settings, judged_settings_document)

    return judged_privacy_settings(judged_settings_document(text))


def stored_research_enabled() -> bool:
    """界面开关的有效值：默认开启，只有明确保存 ``false`` 才算关。

    验收 D4：联网检索是只读能力，默认给模型；用户在设置里关掉后
    持久尊重。缺失/损坏的偏好文件按默认开启（与 enabled() 一致，
    界面开关显示与真实生效值不许两样）。
    """
    return _enabled_value(_read_settings().get("web_research_enabled")) is not False


def _enabled_value(value):
    return _rv.enabled_value_or_none(value)


def set_research_enabled(value: bool) -> bool:
    """持久化界面上的开关；返回写入后的真实值。"""
    path = _settings_path()
    payload = _read_settings()
    parsed = _enabled_value(value)
    payload["web_research_enabled"] = bool(parsed)
    payload["updated_at"] = _now_iso()
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(path, json.dumps(payload, ensure_ascii=False, indent=2))
    return bool(parsed)


def enabled() -> bool:
    """Whether live retrieval is on.

    **默认开启**（验收 D4：只读联网检索默认给模型）。优先级：
    显式环境变量 > 界面保存的选择（明确关才关）> 默认开启。
    环境变量是运维/测试的强制开关；普通用户只在设置页里切换。
    """
    from src.common.bool_value import parse_bool_or_none
    parsed = parse_bool_or_none(os.environ.get(ENABLE_ENV))
    return stored_research_enabled() if parsed is None else parsed


#: 四处文案（BEFORE-INSTALL / 首启向导 / 关于页 / 设置页）必须逐字包含这句。
#: 它同时回答"发什么"和"不发什么"，不留给读者"是不是整段对话都发出去了"的歧义。
DISCLOSURE_CORE = (
    "只发送提炼后的关键词；不发送你的对话内容、对话历史、个人画像、"
    "账号信息或 API Key。"
)


def disclosure_text(providers: Optional[Sequence[str]] = None) -> str:
    """开启前给用户看的一句人话：检索词会发到哪些站点、不会发什么。"""
    names = _rv.provider_names_or_empty(providers) \
        if providers is not None else provider_names()
    hosts = [PROVIDER_HOSTS.get(name, name) for name in names if name]
    unique = list(dict.fromkeys(hosts))
    if not unique:
        return "开启后不会向任何站点发送检索词。"
    return (
        "开启后只会把检索词发到 "
        + "、".join(unique)
        + " 这几个公开站点（无需登录）。"
        + DISCLOSURE_CORE
    )


def timeout_seconds() -> float:
    raw = os.environ.get(TIMEOUT_ENV, "")
    try:
        value = float(raw) if raw else DEFAULT_TIMEOUT_SECONDS
    except (TypeError, ValueError):
        value = DEFAULT_TIMEOUT_SECONDS
    return _rv.timeout_or_default(value, DEFAULT_TIMEOUT_SECONDS)


def provider_names() -> List[str]:
    raw = os.environ.get(PROVIDERS_ENV, "")
    if not raw:
        return list(DEFAULT_PROVIDERS)
    return _rv.provider_names_or_empty(raw.split(","))


# --------------------------------------------------------------------- helpers
def is_time_sensitive(query: str) -> bool:
    lowered = _rv.question_or_empty(query).lower()
    return any(word in lowered for word in _TIME_SENSITIVE)


#: 出网前必须抹掉的个人信息形状。检索目标都是公开英文索引，这些字符没有检索
#: 价值，却会把邮箱/电话/密钥/链接原样带到第三方日志里。
_PII_PATTERNS: Sequence[tuple[re.Pattern[str], str]] = (
    (re.compile(r"https?://\S+", re.IGNORECASE), " "),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), " "),
    (re.compile(r"\b(?:sk|pk|ak|ghp|gho|xox[baprs])[-_][A-Za-z0-9_-]{10,}\b", re.IGNORECASE), " "),
    (re.compile(r"\+?\d[\d\s\-]{7,}\d"), " "),
    (re.compile(r"\b\d{11,}\b"), " "),
    # PII 被替换后残留的"我的邮箱 / 电话"这类标签也没有检索价值，一并去掉。
    (re.compile(r"(我的|本人)?\s*(电子邮箱|邮箱|手机号码|手机号|电话|身份证号|住址)\s*(是|为|[:：])?", re.IGNORECASE), " "),
    (re.compile(r"[\u0000-\u001f\u007f]"), " "),
)

#: 非词表命中的保守上限：完整原句不该出现在任何第三方请求里。
MAX_PHRASE_CHARS = 48


def scrub_personal_data(text: str) -> str:
    """只去掉个人信息/URL/控制字符，不截断、不改写其余内容。

    调用方（例如 ``llm_research``）会先按标点切分句子；如果先切分，
    ``alice@example.com`` 会被拆成 ``alice@example`` + ``com``，之后
    :func:`sanitize_phrase` 的邮箱正则就匹配不到残片了。凡是需要在
    "分词/切句"之前做清洗的路径，都必须先用这个函数。
    """
    if type(text) is not str:
        return ""
    # PII patterns run on the raw bounded text first: gating on
    # text_or_empty first returned "" for any query containing a
    # secret, so the whole research question vanished instead of
    # just its PII (ci33-misc). Still-secret text after scrubbing
    # fails closed empty.
    value = text[:10000]
    for pattern, replacement in _PII_PATTERNS:
        value = pattern.sub(replacement, value)
    value = _rv.text_or_empty(value, 10000)
    return re.sub(r"\s+", " ", value).strip()


def sanitize_phrase(text: str, limit: int = MAX_PHRASE_CHARS) -> str:
    """保守清洗：去掉邮箱/电话/密钥/URL/控制字符，再截断。"""
    value = scrub_personal_data(text)
    value = value[:_rv.phrase_limit(limit)].strip()
    return value.strip(" \t,，。;；:：、-—")


def build_search_phrase(query: str) -> str:
    """Turn a Chinese question into a useful English keyword phrase.

    Deterministic on purpose: the retrieval path must not depend on the model.

    只会发送**提炼后的关键词**：词表命中时用映射出的英文词；词表未命中时也
    绝不整句原样出网，而是先 :func:`sanitize_phrase`（去个人信息 + 截断）。
    """
    # 先清洗再提取：否则 URL / 邮箱 / 密钥里的裸词会被当成"关键词"留在短语里，
    # 最后一步再清洗已经无济于事（链接本身已经被拆成多个单词）。
    text = sanitize_phrase(query, limit=240)
    if not text:
        return ""
    remaining = text
    hints: List[str] = []
    for chinese, english in _CJK_HINTS:
        if chinese and chinese in remaining:
            remaining = remaining.replace(chinese, " ")
            if english:
                hints.append(english)
    ascii_words = [
        word for word in re.findall(r"[A-Za-z0-9][A-Za-z0-9._+-]*", remaining)
        if len(word) >= 2
    ]
    parts: List[str] = []
    for token in hints + ascii_words:
        if token.lower() not in {p.lower() for p in parts}:
            parts.append(token)
    phrase = sanitize_phrase(" ".join(parts))
    if phrase:
        return phrase
    # 词表与 ASCII 词都没有：退到"已清洗 + 已截断"的文本（问句里的"帮我查一下"
    # 这类填充词也已被词表移除），绝不上送完整问题原句。
    return sanitize_phrase(remaining)


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _site_of(url: str) -> str:
    try:
        return urllib.parse.urlsplit(url).netloc.lower()
    except ValueError:
        return ""


def _clean(text: Any, limit: int = 240) -> str:
    value = re.sub(r"\s+", " ", _rv.text_or_empty(text, 10000)).strip()
    return value[:_rv.phrase_limit(limit, 240)]


def _iso(value: Any) -> str:
    """Keep a provider timestamp only when it is parseable; never fabricate one."""
    raw = _rv.text_or_empty(value, 64, single_line=True)
    if not raw:
        return ""
    try:
        parsed = parse_iso_datetime(raw)
    except ValueError:
        return ""
    return parsed.astimezone(timezone.utc).astimezone().isoformat(timespec="seconds")


def _safe_error(exc: BaseException) -> str:
    """A short, non-leaking error label.

    URLs are deliberately excluded: they can contain the user's query, and the
    requirement is that the query is recorded *once* as a query, never smuggled
    into an exception string.
    """
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code}"
    if isinstance(exc, (TimeoutError, socket.timeout, FutureTimeout)):
        return "timeout"
    if isinstance(exc, urllib.error.URLError):
        reason = exc.reason
        return f"network: {reason}" if isinstance(reason, str) else "network unreachable"
    if isinstance(exc, (json.JSONDecodeError, XmlParseError)):
        return "invalid response"
    return type(exc).__name__


#: ``http_get`` 只服务内置检索源：目标主机必须是写死在这里的三个公开
#: API（查询词只进 URL 参数，绝不决定主机名）。重定向同样受此约束。
#: 自定义检索源（``register_provider``）请自带传输层，不要复用本函数。
_ALLOWED_RESEARCH_HOSTS = frozenset(PROVIDER_HOSTS.values())


def _check_target(url: str) -> None:
    """SSRF 检查：每次出网前校验目标，失败抛 ``RuntimeTargetRejected``。

    两层，缺一不可：

    1. 主机白名单 + ``https`` + 无 URL 内嵌凭据 —— 目标主机是写死的三个
       公开 API，查询词进不了主机名，302 跳到别的站也会被拦；
    2. 直连环境下复用 ``src.ai.net_guard`` 做 DNS 解析校验（私网/链路
       本地/保留/回环一律拒绝，解析结果线程级固定，消除 DNS rebinding
       的 TOCTOU 窗口）。

    第 2 层只在**直连**时做：走代理时实际建连目标是代理本身，源站的本地
    解析结果与真实连接无关（沙箱的出网代理就是这样：公网域名在本地解析
    到沙箱内网段，直接校验会把所有公开源都误杀，见 2026-11-12 实测）。
    代理本身是否可信由运行环境决定，不在本函数判定。代理判断与 DNS 层
    校验都收敛到 ``src.ai.net_guard`` 的共享 helper（同一份代理判断、
    同一份三层规则），这里只保留“主机必须是写死的三个检索源”这一层。
    """
    from urllib.parse import urlparse as _urlparse

    from .net_guard import (
        RuntimeTargetRejected,
        assert_safe_runtime_target,
        request_uses_proxy,
    )

    parsed = _urlparse((url or "").strip())
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https":
        raise RuntimeTargetRejected("联网检索只允许 https 目标，已按安全策略拒绝。")
    if parsed.username or parsed.password:
        raise RuntimeTargetRejected("联网检索地址不能包含用户名或密码，已按安全策略拒绝。")
    if host not in _ALLOWED_RESEARCH_HOSTS:
        raise RuntimeTargetRejected("联网检索目标不在内置检索源白名单内，已按安全策略拒绝。")
    try:
        # urllib.request.getproxies() 读环境代理（本函数走 urllib 建连，
        # 这就是它实际会用的配置）；走代理时守卫跳过第 2 层 DNS 检查。
        assert_safe_runtime_target(
            url, context="联网检索", proxied=request_uses_proxy(url)
        )
    except RuntimeTargetRejected:
        raise
    except Exception as exc:  # noqa: BLE001 - 校验本身异常也按拒绝处理
        raise RuntimeTargetRejected(f"联网检索目标校验失败：{type(exc).__name__}") from exc


class _WebResearchRedirectHandler(CredentialSafeRedirectHandler):
    """跟随重定向前重新校验新目标：防止校验时是公网、302 后跳到内网。

    跨源剥凭据头判定归 redirect_guard 唯一权威；本类只加逐跳
    SSRF 复检（http_get 的 headers 可能带调用方凭据）。
    """

    def validate_target(self, url):
        _check_target(url)


def _decode_http_body(raw: bytes, content_type: str) -> str:
    """Decode an HTTP body honouring its declared charset.

    The old unconditional utf-8/replace turned every GBK/Big5 page
    into replacement-character mojibake.  Declared charset first
    (unknown labels fall through), then the shared text-decode
    authority, then replace as the last resort for a research
    fetch that must not die on one bad page.
    """
    charset = ""
    for part in str(content_type or "").split(";")[1:]:
        part = part.strip()
        if part.lower().startswith("charset="):
            charset = part.split("=", 1)[1].strip().strip('"').strip("'")
    if charset:
        try:
            return raw.decode(charset)
        except (LookupError, UnicodeDecodeError):
            pass
    try:
        from src.common.text_decode import decode_text_bytes

        return decode_text_bytes(raw)
    except Exception:  # noqa: BLE001 - last-resort research decode
        return raw.decode("utf-8", errors="replace")


def http_get(url: str, timeout: float, headers: Optional[Dict[str, str]] = None) -> str:
    _check_target(url)
    request_headers = {"User-Agent": _USER_AGENT, "Accept": "*/*"}
    if headers:
        request_headers.update(headers)
    request = urllib.request.Request(url, headers=request_headers)
    opener = urllib.request.build_opener(_WebResearchRedirectHandler())
    with opener.open(request, timeout=timeout) as response:
        raw = response.read(5 * 1024 * 1024 + 1)
        content_type = response.headers.get("Content-Type", "")
    if len(raw) > 5 * 1024 * 1024:
        raise ValueError("web research response exceeds 5 MiB")
    return _decode_http_body(raw, content_type)


# ------------------------------------------------------------------- providers
Provider = Callable[[str, int, float, Optional[int]], List[SourceItem]]


def _hackernews(phrase: str, limit: int, timeout: float, since_days: Optional[int]) -> List[SourceItem]:
    params: Dict[str, Any] = {
        "query": phrase,
        "tags": "story",
        "hitsPerPage": limit,
    }
    if since_days:
        cutoff = int((datetime.now(timezone.utc) - timedelta(days=since_days)).timestamp())
        params["numericFilters"] = f"created_at_i>{cutoff}"
    url = "https://hn.algolia.com/api/v1/search_by_date?" + urllib.parse.urlencode(params)
    payload = json.loads(http_get(url, timeout))
    results: List[SourceItem] = []
    hits = payload.get("hits") if isinstance(payload, dict) else None
    for hit in _rv.dict_rows_or_empty(hits):
        title = _clean(hit.get("title") or hit.get("story_title"))
        link = _rv.http_url_or_empty(hit.get("url"))
        object_id = _rv.text_or_empty(hit.get("objectID"), 32,
                                      single_line=True)
        if not link and object_id.isdigit():
            link = f"https://news.ycombinator.com/item?id={object_id}"
        if not title or not link:
            continue
        results.append(SourceItem(
            title=title,
            url=link,
            site=_site_of(link) or "news.ycombinator.com",
            published_at=_iso(hit.get("created_at")),
            snippet=_clean(hit.get("story_text") or hit.get("comment_text"), 160),
        ))
    return results


def _github(phrase: str, limit: int, timeout: float, since_days: Optional[int]) -> List[SourceItem]:
    query = f"{phrase} in:name,description,readme" if phrase else "AI"
    if since_days:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=since_days)).date().isoformat()
        query += f" created:>{cutoff}"
    params = {"q": query, "sort": "stars", "order": "desc", "per_page": limit}
    url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(params)
    body = http_get(url, timeout, headers={"Accept": "application/vnd.github+json"})
    payload = json.loads(body)
    results: List[SourceItem] = []
    items = payload.get("items") if isinstance(payload, dict) else None
    for item in _rv.dict_rows_or_empty(items):
        name = _clean(item.get("full_name") or item.get("name"), 120)
        link = _rv.http_url_or_empty(item.get("html_url"))
        if not name or not link:
            continue
        stars = _rv.count_or_none(item.get("stargazers_count"))
        description = _clean(item.get("description"), 160)
        snippet = f"{description}（★{stars}）" if stars is not None else description
        results.append(SourceItem(
            title=name,
            url=link,
            site=_site_of(link) or "github.com",
            published_at=_iso(item.get("updated_at") or item.get("created_at")),
            snippet=snippet,
        ))
    return results


_ARXIV_NS = {"atom": "http://www.w3.org/2005/Atom"}


def _arxiv(phrase: str, limit: int, timeout: float, since_days: Optional[int]) -> List[SourceItem]:
    if not phrase:
        return []
    params = {
        "search_query": f"all:{phrase}",
        "start": 0,
        "max_results": limit,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    # 明文 HTTP 会让检索词在链路上可被中间人看到；arXiv 的 API 支持 HTTPS。
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)
    body = http_get(url, timeout)
    root = parse_xml(body)
    results: List[SourceItem] = []
    for entry in root.findall("atom:entry", _ARXIV_NS):
        title = _clean(entry.findtext("atom:title", default="", namespaces=_ARXIV_NS), 160)
        link = _clean(entry.findtext("atom:id", default="", namespaces=_ARXIV_NS), 300)
        published = entry.findtext("atom:published", default="", namespaces=_ARXIV_NS)
        summary = _clean(entry.findtext("atom:summary", default="", namespaces=_ARXIV_NS), 180)
        if not title or not link:
            continue
        results.append(SourceItem(
            title=title,
            url=link,
            site=_site_of(link) or "arxiv.org",
            published_at=_iso(published),
            snippet=summary,
        ))
    return results


def _ddgs(phrase: str, limit: int, timeout: float, since_days: Optional[int]) -> List[SourceItem]:
    """General web search via ddgs (MIT metasearch library, no key/server).

    SearXNG/Firecrawl were rejected for this seat: both AGPL-3.0
    self-hosted servers, wrong licence and form for a single-machine
    package. ddgs aggregates public engines in-process; engine-side
    rate limits/challenges surface as provider errors and are isolated
    by ``search`` like every other provider — never fabricated results.
    """
    if not phrase:
        return []
    from ddgs import DDGS

    timelimit = None
    if since_days:
        timelimit = "w" if since_days <= 7 else "m"
    # 引擎钉死三家并逐主机登记出站（egress_registry），不走 auto
    # 全引擎池——披露与登记必须与实际出站一致。
    rows = DDGS(timeout=max(2, int(timeout))).text(
        phrase, max_results=limit, timelimit=timelimit,
        backend="duckduckgo,bing,brave",
    )
    results: List[SourceItem] = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        title = _clean(row.get("title"), 200)
        link = _rv.http_url_or_empty(row.get("href") or row.get("url"))
        if not title or not link:
            continue
        results.append(SourceItem(
            title=title,
            url=link,
            site=_site_of(link),
            snippet=_clean(row.get("body") or row.get("snippet"), 240),
        ))
    return results


PROVIDERS: Dict[str, Provider] = {
    "ddgs": _ddgs,
    "hackernews": _hackernews,
    "github": _github,
    "arxiv": _arxiv,
}


def register_provider(name: str, provider: Provider) -> None:
    """Replace/extend a provider (the supported extension seam)."""
    names = _rv.provider_names_or_empty(name)
    if names and callable(provider):
        PROVIDERS[names[0]] = provider


# ---------------------------------------------------------------------- search
def _resolve_providers(
    providers: Optional[Sequence[Any]],
) -> List[tuple[str, Optional[Provider]]]:
    if providers is None:
        entries: List[Any] = list(provider_names())
    elif isinstance(providers, str) or callable(providers):
        entries = [providers]
    elif isinstance(providers, (list, tuple)):
        entries = list(providers[:_rv.MAX_PROVIDERS * 4])
    else:
        entries = []
    resolved: List[tuple[str, Optional[Provider]]] = []
    seen: set = set()
    for entry in entries:
        if callable(entry):
            label = _rv.text_or_empty(
                getattr(entry, "__name__", "custom"), 64,
                single_line=True) or "custom"
            key = ("fn", id(entry))
            if key in seen:
                continue
            seen.add(key)
            resolved.append((label, entry))
        else:
            for name in _rv.provider_names_or_empty(entry):
                if name in seen:
                    continue
                seen.add(name)
                resolved.append((name, PROVIDERS.get(name)))
        if len(resolved) >= _rv.MAX_PROVIDERS:
            break
    return resolved[:_rv.MAX_PROVIDERS]


def _dedupe(items: Sequence[SourceItem]) -> List[SourceItem]:
    seen: set[str] = set()
    unique: List[SourceItem] = []
    rows = items if isinstance(items, (list, tuple)) else []
    for item in rows[:_rv.MAX_SOURCES_IN * 4]:
        row = _rv.source_dict_or_none(item)
        if row is None or not row["title"]:
            continue
        key = row["url"].rstrip("/")
        if key in seen:
            continue
        seen.add(key)
        unique.append(SourceItem(
            title=row["title"], url=row["url"], site=row["site"],
            published_at=row["published_at"], snippet=row["snippet"]))
    unique.sort(key=lambda item: item.published_at or "", reverse=True)
    return unique


def search(
    query: str,
    *,
    limit: int = 6,
    timeout: Optional[float] = None,
    providers: Optional[Sequence[Any]] = None,
) -> ResearchReport:
    """Run the configured providers with isolated deadlines. Never raises."""
    started = time.monotonic()
    query = _rv.question_or_empty(query)
    limit = _rv.limit_or_default(limit)
    phrase = build_search_phrase(query)
    budget = _rv.timeout_or_default(timeout, timeout_seconds()) \
        if timeout is not None else timeout_seconds()
    since_days = 7 if is_time_sensitive(query) else None
    resolved = _resolve_providers(providers)
    provider_labels = [name for name, _fn in resolved]
    fetched_at = _now_iso()

    collected: List[SourceItem] = []
    provider_results: List[Dict[str, Any]] = []
    errors: List[str] = []

    if not resolved:
        errors.append("没有启用任何检索源")
    else:
        with ThreadPoolExecutor(max_workers=min(32, max(1, len(resolved)))) as pool:
            futures: Dict[Any, tuple[str, float]] = {}
            for name, fn in resolved:
                if fn is None:
                    errors.append(f"{name}: 未知检索源")
                    provider_results.append({
                        "provider": name, "ok": False, "source_count": 0,
                        "error": "unknown provider",
                    })
                    continue
                futures[pool.submit(fn, phrase, limit, budget, since_days)] = (
                    name, time.monotonic()
                )

            try:
                for future in as_completed(futures, timeout=budget + 1.5):
                    name, submitted = futures[future]
                    elapsed_ms = int((time.monotonic() - submitted) * 1000)
                    try:
                        raw_items = future.result()
                        items = [
                            item for item in (
                                raw_items[:_rv.MAX_SOURCES_IN]
                                if isinstance(raw_items, (list, tuple))
                                else [])
                            if _rv.source_dict_or_none(item)
                            and _rv.source_dict_or_none(item)["title"]
                        ]
                    except BaseException as exc:  # noqa: BLE001 - isolation is the point
                        safe = _safe_error(exc)
                        provider_results.append({
                            "provider": name, "ok": False, "source_count": 0,
                            "elapsed_ms": elapsed_ms, "error": safe,
                        })
                        errors.append(f"{name}: {safe}")
                        continue
                    collected.extend(items)
                    provider_results.append({
                        "provider": name, "ok": True,
                        "source_count": len(items), "elapsed_ms": elapsed_ms,
                    })
                    if not items:
                        errors.append(f"{name}: 无结果")
            except FutureTimeout:
                for future, (name, submitted) in futures.items():
                    if future.done():
                        continue
                    future.cancel()
                    elapsed_ms = int((time.monotonic() - submitted) * 1000)
                    provider_results.append({
                        "provider": name, "ok": False, "source_count": 0,
                        "elapsed_ms": elapsed_ms, "error": "timeout",
                    })
                    errors.append(f"{name}: timeout")

    sources = _dedupe(collected)[:MAX_SOURCES]
    report = ResearchReport(
        query=query,
        search_phrase=phrase,
        fetched_at=fetched_at,
        sources=sources,
        providers=provider_labels,
        ok=bool(sources),
        error="" if sources else "；".join(errors) or "检索没有返回任何来源",
    )

    elapsed_ms = int((time.monotonic() - started) * 1000)
    logger.info(
        "web research providers=%s sources=%d ok=%s elapsed_ms=%d",
        ",".join(provider_labels) or "-",
        len(sources),
        report.ok,
        elapsed_ms,
    )
    _audit_search(report, provider_results, elapsed_ms)
    return report


def _audit_search(
    report: ResearchReport,
    provider_results: Sequence[Dict[str, Any]],
    elapsed_ms: int,
) -> None:
    """Audit the outbound query without recording response bodies or secrets.

    ``sites`` is recorded because the requirement is "目标站点"; it is derived
    from the public result URLs. No headers, cookies or API keys exist here at
    all, and the raw response bodies are intentionally omitted.
    """
    sites = sorted({item.site for item in report.sources if item.site})
    try:
        _audit.emit(
            "p9.web.research",
            module="src.ai.web_research",
            outcome="success" if report.ok else "failure",
            reason="" if report.ok else report.error[:200],
            query=_rv.text_or_empty(report.query, 300),
            search_phrase=report.search_phrase[:200],
            providers=list(report.providers)[:8],
            sites=sites[:8],
            provider_results=[dict(item) for item in provider_results][:8],
            source_count=len(report.sources),
            fetched_at=report.fetched_at,
            elapsed_ms=elapsed_ms,
        )
    except Exception as exc:  # noqa: BLE001 - auditing must never break research
        logger.warning("web research audit failed: %s", type(exc).__name__)


def answer_with_verification(
    query: str,
    *,
    limit: int = 6,
    timeout: Optional[float] = None,
    providers: Optional[Sequence[Any]] = None,
) -> Dict[str, Any]:
    """查资料回答的核实检查点（A3r §3）：有来源才说，没来源标“没来源”，
    查不到老实说查不到。

    这是 researcher 角色的执行链路检查点，不是提示词文案：它跑一次
    :func:`search`，只把**真实返回的来源**写进回答——每条结论都带
    来源 URL；检索不到任何来源时结论就是“查不到”，依据写“没找到依据”，
    绝不编造来源和数字。调用方直接用这份回答，不再让模型凭空补结论。
    """
    query = _rv.question_or_empty(query)
    report = search(query, limit=limit, timeout=timeout, providers=providers)
    sources = [
        {
            "title": item.title,
            "url": item.url,
            "site": item.site,
            "published_at": item.published_at,
        }
        for item in report.sources
    ]
    if report.ok and sources:
        return {
            "query": query,
            "ok": True,
            "conclusion": f"查到 {len(sources)} 条来源，见依据。",
            "reasons": [f"{item['title']}（{item['site']}）" for item in sources],
            "evidence": [item["url"] for item in sources],
            "sources": sources,
            "note": "每条结论都有来源 URL；没来源的不说。",
        }
    return {
        "query": query,
        "ok": False,
        "conclusion": f"查不到：{report.error or '检索没有返回任何来源'}",
        "reasons": [],
        "evidence": [],
        "sources": [],
        "note": "没找到依据。",
    }


def format_sources(sources: Sequence[SourceItem], fetched_at: str) -> str:
    """A deterministic, citable source block. No model involvement."""
    rows = _rv.source_dicts_or_empty(sources)
    if not rows:
        return ""
    stamp = _rv.text_or_empty(fetched_at, 64, single_line=True)
    lines = [f"来源（抓取时间 {stamp}）："]
    for index, row in enumerate(rows, start=1):
        item = SourceItem(title=row["title"], url=row["url"],
                          site=row["site"],
                          published_at=row["published_at"],
                          snippet=row["snippet"])
        published = f"，发布于 {item.published_at}" if item.published_at else ""
        lines.append(f"{index}. {item.title} — {item.site} — {item.url}{published}")
    return "\n".join(lines)


def format_source_dicts(
    sources: Sequence[Dict[str, Any]],
    fetched_at: str = "",
) -> str:
    """Same as :func:`format_sources` for already-serialized sources."""
    return format_sources(_rv.source_dicts_or_empty(sources), fetched_at)


__all__ = [
    "DEFAULT_PROVIDERS",
    "DEFAULT_TIMEOUT_SECONDS",
    "DISCLOSURE_CORE",
    "ENABLE_ENV",
    "MAX_PHRASE_CHARS",
    "PROVIDERS",
    "PROVIDERS_ENV",
    "PROVIDER_HOSTS",
    "ResearchReport",
    "SETTINGS_FILE_ENV",
    "SourceItem",
    "TIMEOUT_ENV",
    "build_search_phrase",
    "answer_with_verification",
    "disclosure_text",
    "enabled",
    "sanitize_phrase",
    "set_research_enabled",
    "stored_research_enabled",
    "format_source_dicts",
    "format_sources",
    "http_get",
    "is_time_sensitive",
    "provider_names",
    "register_provider",
    "search",
    "timeout_seconds",
]
