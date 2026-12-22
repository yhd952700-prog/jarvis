"""GitHub 只读动态摘要（A3 集成与会议组）。

复用已有的 ``src.integrations.github_adapter.GitHubAdapter``（官方
GitHub REST API，``https://api.github.com``），只做**读**：
仓库动态、issue / PR 状态能查、能报。**不做写操作**（不开 issue、
不合 PR、不推代码——写操作走 Hughes 自己在 GitHub 上的正常流程，
机器人代写要另立审批，本轮不做）。

凭证优先认环境变量 ``JARVIS_GITHUB_TOKEN``（Hughes 的个人访问令牌，
建议只给 ``read-only`` 权限；只判断“配了没有”，不读出、不记录、
不返回 token 本身）。PAT 未配时落到连接中心 github 连接（OAuth 路，
``owner_access_token`` 取裸 token；GitHub token 默认不过期）。
两路都没有时抛未接通，不编仓库数据。

判定唯一权威是双引擎 TS 核心
``sidecar/src/github-digest-judgement.ts``（IPC ``github.digest``，
global_legacy 桶，164 批 A）；本模块只是适配层，不再保留 Python
判定副本——configured/status 选取、目标选取、逐仓错误与状态、
计数/切片/number 转换/错误截断全归 TS。PAT 与连接中心 token、
适配器网络探针、共享 centre 探针与状态字典骨架留 Python；
repo 名/标题/url/错误原文不进 IPC 本地回填。核心不可用抛错
fail-closed，绝不回落本地判定编造摘要。

``github_digest`` 接受注入的 ``client``（测试用假对象，不碰真网）；
不注入时按环境变量建真适配器——但**构造时不联网**，只有调用
``list_repositories`` 等方法时才发请求。
"""

from __future__ import annotations

import math
import operator
import unicodedata
from typing import Any

from src.common.env_parse import env_str as _env

from .center_status import center_connected, connection_status_dict

#: 凭证环境变量（只判断“配了没有”）。
GITHUB_TOKEN_ENV = "JARVIS_GITHUB_TOKEN"




def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import github_digest_judgement as contract

    return contract.judge(method, params)


def is_github_configured(center: Any = None, space_id: Any = None) -> bool:
    """PAT 配了，或连接中心 github 已连接（OAuth 路），即算接通。"""
    verdict = _judge("configured", {
        "pat": bool(_env(GITHUB_TOKEN_ENV)), "center": None})
    if verdict.get("need_center"):
        verdict = _judge("configured", {
            "pat": False,
            "center": center_connected(center, "github", space_id)})
    return bool(verdict["configured"])


def github_status(center: Any = None, space_id: Any = None) -> dict[str, Any]:
    """GitHub 接通状态（给设置页与 ``/v1/connections`` 用）。"""
    verdict = _judge("status", {
        "pat": bool(_env(GITHUB_TOKEN_ENV)),
        "center": center_connected(center, "github", space_id)})
    configured = bool(verdict["configured"])
    return connection_status_dict(
        configured,
        route_label="GitHub 官方 REST API（api.github.com，个人访问令牌，只读）",
        source=str(verdict["source"]),
        missing=[GITHUB_TOKEN_ENV] if verdict.get("missing_env") else [],
        setup_steps=[
            "在 GitHub → Settings → Developer settings → Personal access tokens"
            " 建一个令牌，建议只勾读权限（repo:read / issues:read），不要给写权限。",
            "把令牌填进部署环境的 JARVIS_GITHUB_TOKEN（不要发给任何人、不要写进代码）。",
            "在设置 → 连接里填要看的仓库（形如 owner/repo），不填就只看自己的公开动态。",
            "摘要是只读的：能查仓库、issue、PR 的状态，不能代你开 issue、合 PR、推代码。",
        ],
    )


def _default_center() -> Any:
    """默认连接中心（与网关 get_center() 同一默认库路径）。"""
    from .connection_center import ConnectionCenter

    return ConnectionCenter()


def _default_client(center: Any = None, space_id: Any = None) -> Any:
    """建真适配器（构造不联网；没配 token 时抛未接通）。

    顺序：环境变量 PAT 优先；PAT 未配时落到连接中心 github 连接
    （OAuth 路，``owner_access_token`` 取裸 token，GitHub token
    默认不过期）。两路都没有时抛未接通，不编数据。
    """
    token = _env(GITHUB_TOKEN_ENV)
    if not token:
        center = center if center is not None else _default_center()
        try:
            from .connect_apps import account_token
            token = account_token(center, "github", space_id)
        except Exception as exc:
            raise RuntimeError(
                "GitHub 还没接通：请先把个人访问令牌填进 JARVIS_GITHUB_TOKEN，"
                "或在连接中心连 GitHub（OAuth）。"
            ) from exc
    if not token:
        raise RuntimeError(
            "GitHub 还没接通：请先把个人访问令牌填进 JARVIS_GITHUB_TOKEN。"
        )
    from .base_adapter import AuthType, IntegrationConfig
    from .github_adapter import GitHubAdapter

    return GitHubAdapter(
        IntegrationConfig(
            name="github",
            base_url="https://api.github.com",
            auth_type=AuthType.API_KEY,
            api_key=token,
        )
    )




def _char_facts(text: str) -> list[dict[str, Any]]:
    facts: list[dict[str, Any]] = []
    for ch in text:
        if ch.isspace() and ch not in "\x1c\x1d\x1e\x1f":
            facts.append({"kind": "space"})
        elif ch in "+-":
            facts.append({"kind": "sign", "value": 1 if ch == "+" else -1})
        elif ch == "_":
            facts.append({"kind": "underscore"})
        else:
            digit = unicodedata.decimal(ch, None)
            if digit is None:
                facts.append({"kind": "other"})
            else:
                facts.append({"kind": "digit", "value": digit})
    return facts


def _number_fact(raw: Any) -> tuple[dict[str, Any], Exception | None]:
    if isinstance(raw, bool):
        return {"kind": "bool", "value": raw}, None
    if isinstance(raw, int):
        return {"kind": "int", "value": str(raw)}, None
    if isinstance(raw, float):
        if math.isnan(raw):
            value = "nan"
        elif math.isinf(raw):
            value = "inf" if raw > 0 else "-inf"
        else:
            value = repr(raw)
        return {"kind": "float", "value": value}, None
    if isinstance(raw, str):
        return {"kind": "str", "chars": _char_facts(raw)}, None
    try:
        return {"kind": "probe", "probe_value": str(int(raw))}, None
    except Exception as exc:  # noqa: BLE001 - TS selects, re-raised locally
        return {"kind": "probe", "probe_error": True}, exc


def _shape_items(items: list[Any]) -> list[dict[str, Any]]:
    """Extract typed facts in old per-item order
    (number, title, url); the TS core selects the
    earliest conversion/extraction failure and it
    is re-raised locally. Titles/urls stay local.
    """
    facts: list[dict[str, Any]] = []
    raws: list[Any] = []
    texts: list[tuple[str, str]] = []
    fatal_index = -1
    fatal_stage = 0
    fatal_exc: Exception | None = None
    for index, item in enumerate(items):
        try:
            raw = getattr(item, "number", 0) or 0
        except Exception as exc:  # noqa: BLE001
            facts.append({"kind": "probe", "probe_error": True})
            raws.append(None)
            texts.append(("", ""))
            fatal_index, fatal_stage, fatal_exc = index, 0, exc
            break
        fact, probe_exc = _number_fact(raw)
        facts.append(fact)
        raws.append(raw)
        if probe_exc is not None:
            texts.append(("", ""))
            fatal_index, fatal_stage, fatal_exc = index, 0, probe_exc
            break
        try:
            title = str(getattr(item, "title", "") or "")
        except Exception as exc:  # noqa: BLE001
            texts.append(("", ""))
            fatal_index, fatal_stage, fatal_exc = index, 1, exc
            break
        try:
            url = str(getattr(item, "html_url", "") or "")
        except Exception as exc:  # noqa: BLE001
            texts.append((title, ""))
            fatal_index, fatal_stage, fatal_exc = index, 2, exc
            break
        texts.append((title, url))
    verdict = _judge("digest_numbers", {
        "items": facts,
        "extraction_fatal_index": fatal_index,
        "extraction_fatal_stage": fatal_stage,
    })
    fatal = verdict.get("fatal")
    if fatal:
        index = int(fatal["index"])
        kind = str(fatal["kind"])
        if kind in ("probe", "extraction"):
            raise fatal_exc  # type: ignore[misc]
        raw = raws[index]
        if kind == "overflow":
            raise OverflowError("cannot convert float infinity to integer")
        if kind == "value_nan":
            raise ValueError("cannot convert float NaN to integer")
        if kind == "limit":
            digits = sum(1 for c in raw if unicodedata.decimal(c, None)
                         is not None)
            raise ValueError(
                "Exceeds the limit (4300 digits) for integer string "
                f"conversion: value has {digits} digits; use "
                "sys.set_int_max_str_digits() to increase the limit")
        raise ValueError(
            f"invalid literal for int() with base 10: {raw!r}")
    return [
        {"number": int(number), "title": texts[i][0], "url": texts[i][1]}
        for i, number in enumerate(verdict["numbers"])
    ]


def _per_repo_fact(per_repo_issues: Any) -> tuple[dict[str, Any],
                                                  Exception | None]:
    if per_repo_issues is None:
        return {"kind": "none"}, None
    if isinstance(per_repo_issues, bool):
        return {"kind": "bool", "value": per_repo_issues}, None
    if isinstance(per_repo_issues, int):
        return {"kind": "int", "value": str(per_repo_issues)}, None
    try:
        return {"kind": "index",
                "value": str(operator.index(per_repo_issues))}, None
    except TypeError:
        return {"kind": "invalid"}, None
    except Exception as exc:  # noqa: BLE001 - TS selects via assemble
        return {"kind": "invalid"}, exc


def github_digest(
    repos: list[str] | None = None,
    *,
    client: Any = None,
    center: Any = None,
    per_repo_issues: int = 5,
    space_id: Any = None,
) -> dict[str, Any]:
    """读指定仓库的动态摘要：open issue / PR 数与最近的几条。

    ``repos`` 为空时只列“自己的仓库”（``list_repositories``），
    每个仓库取前 ``per_repo_issues`` 条 open issue 与 open PR。
    返回里只有 API 真实返回的数字与标题；调不通时把上游错误如实
    带在 ``error`` 里，``repos`` 为空列表——不编数字。
    ``center`` 供调用方传入连接中心（PAT 未配时落到中心 token）；
    不传时按需建默认中心。判定归 TS 核心（见模块头），本函数只做
    探针与本地回填，核心不可用抛错 fail-closed。
    """
    adapter = client if client is not None else _default_client(
        center=center, space_id=space_id)
    fatal_exc: Exception | None = None
    try:
        targets = list(repos or [])
    except Exception as exc:  # noqa: BLE001 - TS selects, re-raised
        targets = []
        fatal_exc = exc
    plan = _judge("digest_plan", {
        "explicit_count": len(targets), "fatal": fatal_exc is not None})
    if plan.get("fatal"):
        raise fatal_exc  # type: ignore[misc]
    if plan.get("mode") == "list":
        try:
            listed = adapter.list_repositories()
        except Exception as exc:  # noqa: BLE001 - 上游错误如实回，不炸
            error_text = str(exc)
            verdict = _judge("digest_targets", {
                "list_error": True, "error_len": len(error_text),
                "present": [], "fatal": False})
            return {"status": str(verdict["status"]),
                    "error": error_text[:int(verdict["error_cap"])],
                    "repos": []}
        names: list[str] = []
        present: list[bool] = []
        for entry in listed:
            try:
                name = str(getattr(entry, "full_name", "") or "")
            except Exception as exc:  # noqa: BLE001
                fatal_exc = exc
                break
            names.append(name)
            present.append(bool(name))
        verdict = _judge("digest_targets", {
            "list_error": False, "error_len": 0, "present": present,
            "fatal": fatal_exc is not None})
        if verdict.get("fatal"):
            raise fatal_exc  # type: ignore[misc]
        targets = [names[int(i)] for i in verdict["selected"]]
    from .github_adapter import IssueState, PullRequestState

    entries: list[dict[str, Any] | None] = []
    error_texts: list[str | None] = []
    for repo in targets:
        try:
            issues = adapter.list_issues(repo, state=IssueState.OPEN)
            prs = adapter.list_pull_requests(
                repo, state=PullRequestState.OPEN)
        except Exception as exc:  # noqa: BLE001 - 上游错误如实回，不炸
            try:
                error_texts.append(str(exc))
            except Exception as fatal:  # noqa: BLE001
                error_texts.append(None)
                entries.append(None)
                fatal_exc = fatal
                break
            entries.append(None)
            continue
        try:
            issue_count = len(issues)
            pr_count = len(prs)
        except Exception as exc:  # noqa: BLE001
            error_texts.append(None)
            entries.append(None)
            fatal_exc = exc
            break
        try:
            # Old order: list(issues) materialises
            # before the slice index is evaluated.
            issue_list = list(issues)
        except Exception as exc:  # noqa: BLE001
            error_texts.append(None)
            entries.append(None)
            fatal_exc = exc
            break
        per_repo_fact, index_exc = _per_repo_fact(per_repo_issues)
        if index_exc is not None:
            error_texts.append(None)
            entries.append(None)
            fatal_exc = index_exc
            break
        slice_verdict = _judge("digest_slice", {
            "per_repo": per_repo_fact, "issues_len": issue_count,
            "prs_len": pr_count})
        if not slice_verdict.get("valid"):
            # Reproduce the exact Python slice TypeError.
            [][:per_repo_issues]  # type: ignore[misc]
            raise AssertionError("unreachable slice verdict")
        issue_items = issue_list[:int(slice_verdict["issues_stop"])]
        open_issues = _shape_items(issue_items)
        try:
            pr_items = list(prs)[:int(slice_verdict["prs_stop"])]
        except Exception as exc:  # noqa: BLE001
            error_texts.append(None)
            entries.append(None)
            fatal_exc = exc
            break
        open_prs = _shape_items(pr_items)
        entries.append({
            "repo": repo,
            "open_issue_count": issue_count,
            "open_pr_count": pr_count,
            "open_issues": open_issues,
            "open_prs": open_prs,
        })
        error_texts.append(None)
    verdict = _judge("digest_assemble", {
        "fatal": fatal_exc is not None,
        "repos": [
            {"error_len": len(text) if text is not None else None}
            for text in error_texts
        ],
    })
    if verdict.get("fatal"):
        raise fatal_exc  # type: ignore[misc]
    out: list[dict[str, Any]] = []
    for index, entry in enumerate(entries):
        if entry is not None:
            out.append(entry)
        else:
            cap = int(verdict["error_caps"][index])
            out.append({
                "repo": targets[index],
                "error": str(error_texts[index])[:cap],
                "open_issues": [], "open_prs": [],
            })
    result: dict[str, Any] = {
        "status": str(verdict["status"]), "repos": out}
    error_index = int(verdict["error_index"])
    if error_index >= 0:
        cap = int(verdict["error_caps"][error_index])
        result["error"] = str(error_texts[error_index])[:cap]
    return result
