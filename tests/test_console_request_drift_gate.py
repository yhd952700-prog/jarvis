"""控制台**写请求体**漂移门禁 —— 前端真的发出去的字段，必须与后端接受的字段一致。

为什么这个测试存在（与 ``test_contracts_drift_gate.py`` 互为镜像）
------------------------------------------------------------------
``test_contracts_drift_gate.py`` 守的是**响应**方向：``contracts.ts`` 声明了某字段，
后端就真的得发出来（否则界面渲染 ``undefined``）。

本文件守的是**请求**方向，它拦的是一类**更隐蔽**的缺陷 —— 前端类型声明里**有**
这个字段、``npx tsc -b`` 也全绿，但 ``JSON.stringify`` 的请求体里**根本没有**它：

    operator.ts   createGoal(body) {
      body: JSON.stringify({
        natural_language, scope, plan_mode, verification_criteria, background,
        // ← project_id 在此丢失
      })
    }

TypeScript 只校验「``CreateGoalBody`` 允许传 ``project_id``」，**不校验**
``project_id`` 有没有被序列化进请求体。于是调用方传了 ``project_id``，后端收到的
却永远是默认 ``None``：目标落成"独立目标"，归属关系被**静默丢弃**，没有任何报错。

两个互不相关的真相交叉验证
--------------------------
    前端 ``JSON.stringify({...})`` 的键   ← 从 console-src 原文解析
    后端 Pydantic 请求模型的字段          ← 从运行中的网关路由表实时取

两侧谁也不是从谁推出来的。任一侧单独漂移，这里就变红。

重推导说明（FULLMARKS Step2-Early E1 §12-2 清单 2-2，主线裁定 2026-12-09）
------------------------------------------------------------------------
os 世代的集中式 ``operator.ts``（createGoal/hireEmployee/createProject）已随
consoleos 线删除；console-src 无集中写入口，写调用散在各页内联 ``api()`` /
``fetch()`` / ``postJson()`` / ``api.post()`` / ``api.put()`` 里。本文件按裁定
重推导为**扫描式门禁**：扫描 console-src 全部内联写调用，与后端请求模型逐项
比对字段（``WRITE_CALLS`` 对照表）。

判据（原门的集合相等按端点形态放宽为两档，理由见下）
----------------------------------------------------
* ``exact``：前端键集 == 后端模型字段集。用于创建类端点——前端理应把模型字段
  发全（缺一个就是产品面不可达）。
* ``subset``：前端键集 ⊆ 模型字段集，且必填字段 ⊆ 前端键集。用于模型含大量
  可选字段的端点（例行程序创建、Bot 创建、聊天等）：前端只发它负责的那部分，
  但发的每个键后端必须认识、必填的必须发。多出来的键 → 后端要么 422、要么
  静默忽略（都要暴露）；少发的必填键 → 该能力不可达。
  归属字段（``space_id``/``company_id``/``agent_id``）同属此档（o 批定性）：
  连接中心 connect/visible-bots 与保险库 entries 的归属字段全为可选，
  省略语义由后端定死（connect 全省略=PRESERVE 保留归属、visible-bots
  省略按条目归属解析、vault PATCH 不带 ``space_id`` 保持原归属）。
  p1 批旧控制台已补归属选择器（真值来源 GET /v1/companies，见
  components/OwnershipPicker.tsx + lib/ownership.ts）：connect/oauth/
  vault/ownership 调用点带 ``space_id``/``company_id`` 真值（保持归属
  时为 undefined 不序列化=省略，选全局为显式 ``""`` 解绑并明示
  global_legacy），visible-bots 带条目自身 ``space_id`` 真值。
  档位仍为 ``subset`` 不收紧 ``exact``（p1 任务书口径，依据见
  JOURNAL-p1-oldconsole-ownership.md §3）：省略是后端定死语义，
  exact 会逼前端填 ``null``/``""`` 假值；subset 判据本身不变、
  逐点守卫。q 批补 ``agent_id`` 选择器（真源 GET
  /v1/workbench/bots，按所选 Space 过滤）与 oauth ``scopes``
  选择器（枚举真源后端条目 ``default_scopes``，全选省略/子集
  真值/全不选拦截），8 点键集登记同步含新键，档位仍 subset。
* ``empty``：前端发空体 ``{}`` 或无体；有模型时要求模型无必填字段（空体可被
  接受），无模型时只要求路由存在。
* ``dynamic``：请求体是先拼后发的变量对象（如例行程序改时间窗：只发改了的
  那几项）。扫描取「可能发出的键集」：要求可能键 ⊆ 模型字段，且模型无必填
  字段（任意子集都须合法）。

边界（明确不在本门禁内，勿误读为遗漏）
--------------------------------------
* 通用触发器——``lib/api.ts`` 的 ``act()``、``lib/ui.tsx`` 的 ``Actions``
  （各页 ``ACTS`` 表）、``Settings.tsx`` 的 ``post()``：它们向数据给定的
  路径固定发 ``{}``，从不组装字段；其漂移形态是"端点要表单而按钮给不了"，
  属 UI 完备性缺口，不是请求字段漂移。本门禁只钉死这些 helper 本身的行为
  （见 ``VARIABLE_CALL_SITES``：路径/方法恒为变量），不逐项比对它们能打到
  的路径。勘查结论（2026-12-09，见 E1 裁定执行收口笔记）：7 个 ACTS 按钮
  与 2 个 Settings 唤醒按钮发 ``{}`` 到要求必填字段/文件的端点（如
  ``POST /v1/accounts/register``、``POST /v1/voice/wake/listening``），
  点了只会 422——已报主线排期产品修复，不由本门禁冒充覆盖。
* GET 调用不在本表里（无请求体可查）。

解析前先剥注释：本文件自己就在说明里写了字段名，若不剥注释，会把说明文字
当成"已接线的键"，门禁反而被自己的注释骗绿。剥的顺序必须是「先行注释、后块
注释」（行注释里的孤立 ``/*`` 会吃掉配对）。
"""

from __future__ import annotations

import functools
import pathlib
import re

import pytest

#: 独立于产品代码推导的路径：``tests/`` → 仓库根 → 前端src。
_CONSOLE_SRC = pathlib.Path(__file__).resolve().parents[1] / (
    "console-src/src"
)

#: 写调用点的五元组：(源码相对路径, 方法, 路径模板, 体种类, 键集)。
#: 体种类：json（字面量对象）/ empty（``{}`` 或 ``"{}"``）/ form（FormData）/
#: none（无体）/ dynamic（变量拼装体，键集 = 可能发出的键）。
Site = tuple[str, str, str, str, frozenset]


def _strip_comments(text: str) -> str:
    """先剥行注释、再剥块注释（顺序与 test_console_invariants 同因，勿调换）。"""
    text = re.sub(r"^\s*//.*$", "", text, flags=re.M)
    return re.sub(r"/\*.*?\*/", "", text, flags=re.S)


def _brace_match(text: str, open_idx: int) -> int:
    """取 ``text[open_idx]``（一个 ``{``/``[``/``(``）的配对闭括号下标。"""
    depth, cur = 0, open_idx
    while cur < len(text):
        char = text[cur]
        if char in "\"'`":
            quote = char
            cur += 1
            while cur < len(text) and text[cur] != quote:
                if text[cur] == "\\":
                    cur += 1
                cur += 1
            cur += 1
            continue
        if char in "{[(":
            depth += 1
        elif char in "}])":
            depth -= 1
            if depth == 0:
                return cur
        cur += 1
    raise AssertionError("unbalanced braces")


def _top_level_keys(obj_text: str) -> set[str]:
    """取对象字面量（含外层花括号）的顶层键集合。

    顶层 = 深度 1 的 ``name:`` 声明或简写键（``{enabled}`` / ``{label, fields}``）。
    值里的嵌套对象不展开（请求体不会把嵌套当成后端字段）；字符串字面量按
    词法跳过（``"08:00"`` 里的 ``08`` 不是键）。
    """
    assert obj_text.startswith("{") and obj_text.endswith("}")
    body = obj_text[1:-1]
    keys: set[str] = set()
    index, total, depth = 0, len(body), 0

    def skip_value(pos: int) -> int:
        """跳过一个键的值，直至同层 ``,`` 或对象结尾（字符串/嵌套均按词法处理）。"""
        inner = 0
        while pos < total:
            char = body[pos]
            if char in "\"'`":
                quote = char
                pos += 1
                while pos < total and body[pos] != quote:
                    if body[pos] == "\\":
                        pos += 1
                    if quote == "`" and body[pos : pos + 2] == "${":
                        sub = body.index("{", pos)
                        pos = _brace_match(body, sub) + 1
                        continue
                    pos += 1
                pos += 1
                continue
            if char in "{[(":
                inner += 1
            elif char in "}])":
                if inner == 0:
                    return pos
                inner -= 1
            elif char == "," and inner == 0:
                return pos
            pos += 1
        return pos

    ident_re = re.compile(r"([A-Za-z_$][\w$]*)\s*")
    while index < total:
        char = body[index]
        if char in "\"'`":
            quote = char
            end = index + 1
            while end < total and body[end] != quote:
                if body[end] == "\\":
                    end += 1
                end += 1
            word = body[index + 1 : end]
            nxt = end + 1
            while nxt < total and body[nxt] in " \t\n":
                nxt += 1
            if nxt < total and body[nxt] == ":":
                keys.add(word)
                index = skip_value(nxt + 1)
                continue
            index = end + 1
            continue
        if char in "{[(":
            depth += 1
            index += 1
            continue
        if char in "}]":
            depth -= 1
            index += 1
            continue
        if depth == 0:
            match = ident_re.match(body, index)
            if match:
                word = match.group(1)
                nxt = match.end()
                while nxt < total and body[nxt] in " \t\n":
                    nxt += 1
                if nxt < total and body[nxt] == ":":
                    keys.add(word)
                    index = skip_value(nxt + 1)
                    continue
                if nxt >= total or body[nxt] in ",}":
                    # 简写键（``{enabled}`` / ``{label, fields}``；末尾键后即对象结尾）。
                    keys.add(word)
                    index = nxt
                    continue
                index = match.end()
                continue
        index += 1
    return keys


def _path_literal(text: str, start: int) -> tuple[str, int] | None:
    """从 ``start`` 起读一个字符串字面量（路径模板），返回（内容，闭引号后下标）。"""
    if start >= len(text) or text[start] not in "\"'`":
        return None
    quote = text[start]
    cur = start + 1
    while cur < len(text) and text[cur] != quote:
        if text[cur] == "\\":
            cur += 1
        cur += 1
    if cur >= len(text):
        return None
    return text[start + 1 : cur], cur + 1


def _scan_write_calls() -> tuple[set[Site], set[tuple[str, str]]]:
    """扫描 console-src 全部内联写调用。

    返回（写调用点集合，变量路径调用点集合）。后者是通用 helper 的定义处
    （``api()`` / ``postJson()`` / ``act()`` 等，路径是形参）：它们不在对照
    表里，但必须被钉死——新增一个通用 helper 而不登记，覆盖测试即变红。
    """
    sites: set[Site] = set()
    variable: set[tuple[str, str]] = set()
    call_re = re.compile(r"(?<![\w.])(api|fetch|postJson|deleteJson)\(\s*([\"'`])")
    dot_re = re.compile(r"api\.(post|put)(?:<[^>]*>)?\(\s*([\"'`])")
    act_re = re.compile(r"(?<![\w.])act\(\s*([\"'`])")
    var_re = re.compile(r"(?<![\w.])(api|fetch)\((?!\s*[\"'`])")
    var_dot_re = re.compile(r"api\.(post|put|get)(?:<[^>]*>)?\((?!\s*[\"'`])")
    var_act_re = re.compile(r"\.act\((?!\s*[\"'`])")
    for path in sorted(_CONSOLE_SRC.rglob("*")):
        if path.suffix not in {".ts", ".tsx"}:
            continue
        rel = str(path.relative_to(_CONSOLE_SRC))
        text = _strip_comments(path.read_text(encoding="utf-8"))
        for match in var_re.finditer(text):
            variable.add((rel, match.group(1)))
        for match in var_dot_re.finditer(text):
            variable.add((rel, "api." + match.group(1)))
        for match in var_act_re.finditer(text):
            variable.add((rel, "act"))
        for match in call_re.finditer(text):
            callee = match.group(1)
            got = _path_literal(text, match.end() - 1)
            if got is None:  # pragma: no cover - 正则已保证引号在位
                continue
            url, after = got
            if callee == "deleteJson":
                sites.add((rel, "DELETE", url, "none", frozenset()))
                continue
            if callee == "postJson":
                rest = text[after:]
                body_match = re.match(r"\s*,\s*\{", rest)
                if not body_match:  # pragma: no cover - 防御：非字面量体
                    sites.add((rel, "POST", url, "dynamic", frozenset()))
                    continue
                open_idx = rest.index("{", body_match.start())
                end_idx = _brace_match(rest, open_idx)
                keys = _top_level_keys(rest[open_idx : end_idx + 1])
                kind = "empty" if not keys else "json"
                sites.add((rel, "POST", url, kind, frozenset(keys)))
                continue
            # api() / fetch()：选项对象里取 method + body。
            rest = text[after:]
            opts_match = re.match(r"\s*,\s*\{", rest)
            if not opts_match:
                continue  # 无选项对象即 GET 调用，不在写门禁内
            open_idx = rest.index("{", opts_match.start())
            end_idx = _brace_match(rest, open_idx)
            opts = rest[open_idx + 1 : end_idx]
            method_match = re.search(r"method\s*:\s*[\"'](\w+)[\"']", opts)
            method = method_match.group(1) if method_match else "GET"
            if method == "GET":
                continue
            body_match = re.search(r"body\s*:\s*", opts)
            if not body_match:
                sites.add((rel, method, url, "none", frozenset()))
                continue
            body = opts[body_match.end() :]
            if body.startswith("JSON.stringify("):
                arg = body[len("JSON.stringify(") :]
                if arg.startswith("{"):
                    arg_end = _brace_match(arg, 0)
                    keys = _top_level_keys(arg[: arg_end + 1])
                    kind = "empty" if not keys else "json"
                    sites.add((rel, method, url, kind, frozenset(keys)))
                else:
                    ident = re.match(r"([A-Za-z_$][\w$]*)", arg)
                    if ident is None:  # pragma: no cover - 防御
                        sites.add((rel, method, url, "dynamic", frozenset()))
                    else:
                        name = ident.group(1)
                        assigned = sorted(
                            set(re.findall(re.escape(name) + r"\.([A-Za-z_$][\w$]*)\s*=", text))
                        )
                        sites.add((rel, method, url, "dynamic", frozenset(assigned)))
            elif body.startswith(("\"", "'")):
                quote = body[0]
                lit_end = body.index(quote, 1)
                literal = body[1:lit_end]
                kind = "empty" if literal.strip() in ("{}", "") else "string"
                sites.add((rel, method, url, kind, frozenset()))
            else:
                ident = re.match(r"([A-Za-z_$][\w$]*)", body)
                if ident is None:  # pragma: no cover - 防御
                    sites.add((rel, method, url, "dynamic", frozenset()))
                else:
                    name = ident.group(1)
                    fields = sorted(
                        set(re.findall(re.escape(name) + r"\.append\(\s*[\"']([^\"']+)[\"']", text))
                    )
                    sites.add((rel, method, url, "form", frozenset(fields)))
        for match in dot_re.finditer(text):
            verb = match.group(1)
            got = _path_literal(text, match.end() - 1)
            if got is None:  # pragma: no cover - 正则已保证引号在位
                continue
            url, after = got
            rest = text[after:]
            body_match = re.match(r"\s*,\s*\{", rest)
            if not body_match:
                sites.add((rel, verb.upper(), url, "none", frozenset()))
                continue
            open_idx = rest.index("{", body_match.start())
            end_idx = _brace_match(rest, open_idx)
            keys = _top_level_keys(rest[open_idx : end_idx + 1])
            kind = "empty" if not keys else "json"
            sites.add((rel, verb.upper(), url, kind, frozenset(keys)))
        for match in act_re.finditer(text):
            # GovernancePage 的本地 act(path, body?)：经 apiFaces 的 api.post 转发。
            got = _path_literal(text, match.end() - 1)
            if got is None:  # pragma: no cover - 正则已保证引号在位
                continue
            url, after = got
            rest = text[after:]
            body_match = re.match(r"\s*,\s*\{", rest)
            if body_match:
                open_idx = rest.index("{", body_match.start())
                end_idx = _brace_match(rest, open_idx)
                keys = _top_level_keys(rest[open_idx : end_idx + 1])
                kind = "empty" if not keys else "json"
                sites.add((rel, "POST", url, kind, frozenset(keys)))
            elif re.match(r"\s*,\s*undefined", rest):
                sites.add((rel, "POST", url, "none", frozenset()))
    return sites, variable


@functools.lru_cache(maxsize=1)
def _live_routes() -> dict:
    """运行中的网关路由表：(方法, 归一化路径) → (模型名, 字段集, 必填集)。

    归一化：``{param}`` 与 ``${...}`` 段一律记为 ``{}``。遍历须同时处理
    FastAPI 0.141 的 ``_IncludedRouter`` 包装（前缀在
    ``include_context.prefix`` 里）与 Starlette ``Mount``（前缀在挂载路径里），
    否则会漏掉整片挂载子应用的路由（勘查中两次漏网的教训：先按 ``route.path``
    直读漏了 ``/v1/knowledge/*``，再按挂载前缀漏了 ``/v1/employees/*``；
    以 TestClient 401/404 实测为准才定稿）。
    """
    from src.common.input_guard import body_model_from_field
    from src.gateway.main import get_app

    found: dict = {}

    def walk(routes, prefix: str = "") -> None:
        for route in routes:
            if type(route).__name__ == "Mount":
                sub = getattr(route.app, "routes", [])
                mount = (getattr(route, "path", "") or "").replace("{path:path}", "")
                walk(sub, prefix + mount)
                continue
            context = getattr(route, "include_context", None)
            child_prefix = prefix + (getattr(context, "prefix", "") or "")
            children = getattr(route, "routes", None)
            if children is None:
                original = getattr(route, "original_router", None)
                children = getattr(original, "routes", None)
            if children:
                walk(children, child_prefix)
                continue
            path = getattr(route, "path", None)
            if not path:
                continue
            full = child_prefix + path
            for method in sorted(getattr(route, "methods", None) or ()):
                body_field = getattr(route, "body_field", None)
                model = body_model_from_field(body_field) if body_field is not None else None
                if model is None:
                    found[(method, full)] = (None, frozenset(), frozenset())
                else:
                    fields = getattr(model, "model_fields", None) or getattr(model, "__fields__", {})
                    required = frozenset(
                        name
                        for name, field in fields.items()
                        if getattr(field, "is_required", lambda: False)()
                    )
                    found[(method, full)] = (model.__name__, frozenset(fields), required)

    walk(list(get_app().routes))
    return found


def _is_id_expression(expr: str) -> bool:
    """表达式是否是不透明资源 id（如 ``r.routine_id`` / ``botId`` / ``a.id``）。

    解包 ``encodeURIComponent(...)``，``||`` 的每个分支都须以 id 结尾
    （大小写不敏感）。不透明 id 永远不会等于后端路径里的字面词（如
    ``settings``），故它只 match 后端参数段。
    """
    expr = expr.strip()
    while expr.startswith("encodeURIComponent(") and expr.endswith(")"):
        expr = expr[len("encodeURIComponent(") : -1].strip()
    for branch in expr.split("||"):
        ident = branch.strip().split(".")[-1]
        if not ident.lower().endswith("id"):
            return False
    return True


def _segment_alternatives(segment: str) -> frozenset | str | None:
    """前端路径段的取值形态。

    * 字面段 → 它自身的单元素集。
    * 三元表达式 ``${cond?"a":"b"}`` → 字面分支集 ``{"a", "b"}``。
    * 不透明 id（见 ``_is_id_expression``）→ 哨兵 ``"ID"``：只 match 参数段。
    * 其余变量（如 ``${action}`` / ``${kind}``，取值就是字面动作名）→ None：
      参数段与字面段都可 match。
    """
    if "${" not in segment:
        return frozenset({segment})
    inner = segment[segment.index("${") + 2 : segment.rindex("}")]
    if "?" in inner:
        literals = re.findall(r"[\"']([^\"']+)[\"']", inner)
        if literals:
            return frozenset(literals)
        return None
    if _is_id_expression(inner):
        return "ID"
    return None


def _resolve_matches(method: str, path_template: str) -> list:
    """全部命中路由的 (路径, 签名) 列表（段匹配规则见 _resolve）。"""
    routes = _live_routes()
    wanted = [_segment_alternatives(part) for part in path_template.split("/")]
    matches = []
    for (route_method, route_path), signature in routes.items():
        if route_method != method:
            continue
        segments = route_path.split("/")
        if len(segments) != len(wanted):
            continue
        ok = True
        for alternatives, got in zip(wanted, segments):
            if got.startswith("{") and got.endswith("}"):
                continue
            if alternatives is None:
                continue
            if alternatives == "ID":
                ok = False
                break
            if got not in alternatives:
                ok = False
                break
        if ok:
            matches.append((route_path, signature))
    return matches


def _resolve(method: str, path_template: str) -> tuple:
    """把前端路径模板解析到后端路由签名（模型名，字段集，必填集）。

    段匹配规则（与后端分发语义一致）：
    * 后端参数段 ``{param}`` 接受前端任何段；
    * 后端字面段只接受前端字面段（相等）、三元表达式的字面分支（含该字面）、
      或枚举型变量（``${action}`` / ``${kind}``，取值就是字面动作名）；
      不透明 id（``${r.routine_id}`` 之类）**不** match 后端字面段——否则
      ``${r.routine_id}`` 会把 ``/v1/routines/settings/pause-all`` 也认作
      命中（勘查中实测到的误 match）。
    一个模板可对应多个具体路由（如审批三动作、例行程序 enable/disable）：
    要求全部命中路由的签名一致，否则模板有歧义，测试失败逼人显式拆分。
    无命中即路由不存在（404 类漂移），失败。
    """
    matches = _resolve_matches(method, path_template)
    assert matches, (
        f"{method} {path_template} 在后端路由表里不存在 —— 前端在向 404 发写请求"
    )
    signatures = {signature for _, signature in matches}
    assert len(signatures) == 1, (
        f"{method} {path_template} 命中多个体模型不一致的路由："
        f"{sorted(path for path, _ in matches)} —— 模板有歧义，须显式拆分"
    )
    return matches[0][1]

#: 「前端写调用点 ↔ 比对档位」对照表。
#:
#: 键 = 扫描器产出的写调用点五元组（文件，方法，路径模板，体种类，键集）；
#: 值 = 比对档位（exact / subset / empty / dynamic，见文件头判据）。
#: 这张表本身是**声明**：只要某个写动作被登记在这里，前端就必须真的把
#: 后端能收的字段按档位发出去 —— 而不是"类型里写了、wire 上没有"。
#: 新增写调用而不登记，对照表覆盖测试即变红；改前端键而不改表，钉死测试即变红。
#: E24 (2026-12-11) 按扫描实数全量重登记：111 调用点（原表 62，
#: 新增 55、失效 6）；每条档位经 _check_entry 对后端模型实测后写入。
#: o 批：ConnectionsPage 三 connect + visible-bots、VaultSection
#: entries POST/PATCH 共 6 点 exact->subset（归属可选字段，理由见
#: 文件头 subset 判据）；与同页 oauth/start 既有 subset 口径一致。
#: p1 批：旧控制台补归属选择器，上述 6 点 + oauth/start 键集更新为
#: 含 space_id/company_id 真值，新增 ownership PUT 一点；档位全
#: 保持 subset（口径依据见文件头与 JOURNAL-p1 §3）。
#: q 批：同 8 点键集 +agent_id（oauth/start 另 +scopes），档位仍
#: subset（依据 JOURNAL-q-agent-selector.md）。
WRITE_CALLS: dict[Site, str] = {
    (('auth.ts', 'POST', '/v1/auth/lock', 'empty', frozenset())): 'empty',
    (('auth.ts', 'POST', '/v1/auth/local-session', 'json', frozenset({'client'}))): 'exact',
    (('auth.ts', 'POST', '/v1/auth/refresh', 'json', frozenset({'refresh_token'}))): 'exact',
    (('auth.ts', 'POST', '/v1/auth/unlock', 'json', frozenset({'secret', 'totp_code'}))): 'exact',
    (('auth.ts', 'PUT', '/v1/auth/idle-lock/settings', 'json', frozenset({'idle_timeout_seconds'}))): 'exact',
    (('components/BotModelPicker.tsx', 'PUT', '/api/v2/agents/${encodeURIComponent(bot.id)}/model-binding', 'dynamic', frozenset())): 'dynamic',
    (('components/IdleLock.tsx', 'POST', '/v1/auth/logout', 'none', frozenset())): 'empty',
    (('components/SharedThread.tsx', 'POST', '/v1/threads/${thread.thread_id}/handoff', 'json', frozenset({'to_bot'}))): 'exact',
    (('components/SharedThread.tsx', 'POST', '/v1/threads/${thread.thread_id}/message', 'json', frozenset({'bot_name', 'text'}))): 'exact',
    (('components/SharedThread.tsx', 'POST', '/v1/threads/shared', 'json', frozenset({'bot_names', 'title'}))): 'exact',
    (('pages/Approvals.tsx', 'DELETE', '/v1/approvals-center/rules/${ruleId}', 'none', frozenset())): 'empty',
    (('pages/Approvals.tsx', 'POST', '/v1/approvals-center/${id}/${action}', 'json', frozenset({'comment'}))): 'exact',
    (('pages/Approvals.tsx', 'POST', '/v1/approvals-center/apply-rules', 'empty', frozenset())): 'empty',
    (('pages/Backup.tsx', 'POST', '/v1/a2a/backup/restore-latest', 'empty', frozenset())): 'empty',
    (('pages/Backup.tsx', 'POST', '/v1/a2a/backup/run-now', 'empty', frozenset())): 'empty',
    (('pages/Backup.tsx', 'POST', '/v1/accounts/backup/export', 'json', frozenset({'passphrase', 'scope'}))): 'subset',
    (('pages/CapabilityCenter.tsx', 'DELETE', '/v1/skills/${encodeURIComponent(skill.id)}', 'none', frozenset())): 'empty',
    (('pages/CapabilityCenter.tsx', 'DELETE', '/v1/skills/${encodeURIComponent(skill.id)}/bind/${encodeURIComponent(employee)}', 'none', frozenset())): 'empty',
    (('pages/CapabilityCenter.tsx', 'POST', '/v1/skills/${encodeURIComponent(skill.id)}/${on?"enable":"disable"}', 'empty', frozenset())): 'empty',
    (('pages/CapabilityCenter.tsx', 'POST', '/v1/skills/${encodeURIComponent(skill.id)}/bind', 'json', frozenset({'employee'}))): 'exact',
    (('pages/CapabilityCenter.tsx', 'POST', '/v1/skills/${encodeURIComponent(skill.id)}/rating', 'json', frozenset({'comment', 'stars'}))): 'exact',
    (('pages/CapabilityCenter.tsx', 'POST', '/v1/skills/${encodeURIComponent(skill.id)}/test', 'empty', frozenset())): 'empty',
    (('pages/CapabilityCenter.tsx', 'POST', '/v1/skills/install/local', 'json', frozenset({'path'}))): 'exact',
    (('pages/CapabilityCenter.tsx', 'POST', '/v1/skills/library/install', 'json', frozenset({'name'}))): 'exact',
    (('pages/Computers.tsx', 'POST', '/v1/desktop-control/sessions/${encodeURIComponent(selId)}/actions', 'json', frozenset({'kind', 'params'}))): 'subset',
    (('pages/Computers.tsx', 'POST', '/v1/desktop-control/sessions/${encodeURIComponent(selId)}/close', 'empty', frozenset())): 'empty',
    (('pages/Computers.tsx', 'POST', '/v1/sync/enable', 'json', frozenset({'enabled'}))): 'exact',
    (('pages/Computers.tsx', 'POST', '/v1/sync/run', 'json', frozenset({'peer'}))): 'subset',
    (('pages/Settings.tsx', 'POST', '/v1/sync/enable', 'json', frozenset({'enabled'}))): 'exact',
    (('pages/Settings.tsx', 'POST', '/v1/sync/run', 'json', frozenset({'peer'}))): 'subset',
    # B28 界面迁移：ConnectionsPage 旧单条目面 7 写点迁账号面
    # /v1/connect-apps（建账号 + connect-*/oauth/start/revoke/
    # ownership/visible-bots 共 8 点；员工选择落 visible-bots，
    # 账号面无 agent 归属字段）。
    (('pages/ConnectionsPage.tsx', 'POST', '/v1/connect-apps/accounts', 'json', frozenset({'company_id', 'service_id', 'space_id'}))): 'subset',
    (('pages/ConnectionsPage.tsx', 'POST', '/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/connect-api-key', 'json', frozenset({'api_key'}))): 'subset',
    (('pages/ConnectionsPage.tsx', 'POST', '/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/connect-slack', 'json', frozenset({'bot_token', 'signing_secret'}))): 'exact',
    (('pages/ConnectionsPage.tsx', 'POST', '/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/connect-wordpress', 'json', frozenset({'app_password', 'site_url', 'username'}))): 'exact',
    (('pages/ConnectionsPage.tsx', 'POST', '/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/oauth/start', 'json', frozenset({'redirect_uri', 'scopes'}))): 'exact',
    (('pages/ConnectionsPage.tsx', 'POST', '/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/revoke', 'none', frozenset())): 'empty',
    (('pages/ConnectionsPage.tsx', 'PUT', '/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/ownership', 'json', frozenset({'company_id', 'space_id'}))): 'exact',
    (('pages/ConnectionsPage.tsx', 'PUT', '/v1/connect-apps/accounts/${encodeURIComponent(accountId)}/visible-bots', 'json', frozenset({'visible_bots'}))): 'exact',
    (('pages/GovernancePage.tsx', 'POST', '/v1/governance/control/emergency-stop', 'json', frozenset({'reason'}))): 'subset',
    (('pages/GovernancePage.tsx', 'POST', '/v1/governance/control/emergency-stop/clear', 'none', frozenset())): 'empty',
    (('pages/GovernancePage.tsx', 'POST', '/v1/governance/control/pause', 'json', frozenset({'reason', 'scope', 'target'}))): 'exact',
    (('pages/GovernancePage.tsx', 'POST', '/v1/governance/control/resume', 'json', frozenset({'scope', 'target'}))): 'subset',
    (('pages/GovernancePage.tsx', 'POST', '/v1/governance/tool-whitelist/${kind}', 'json', frozenset({'bot_key', 'tool_name'}))): 'exact',
    (('pages/Inbox.tsx', 'POST', '/v1/inbox/messages/${m.id}/read', 'empty', frozenset())): 'empty',
    (('pages/Knowledge.tsx', 'POST', '/v1/knowledge/maintenance/reindex', 'empty', frozenset())): 'empty',
    (('pages/Knowledge.tsx', 'POST', '/v1/knowledge/search', 'json', frozenset({'query'}))): 'subset',
    (('pages/Memory.tsx', 'DELETE', '/v1/memory/entries/${encodeURIComponent(id)}', 'none', frozenset())): 'empty',
    (('pages/Memory.tsx', 'POST', '/v1/memory/export', 'json', frozenset({'format', 'scope'}))): 'exact',
    (('pages/ModelManager.tsx', 'POST', '/api/v2/model-hub/discover-preview', 'json', frozenset({'adapter_type'}))): 'subset',
    (('pages/ModelManager.tsx', 'POST', '/api/v2/model-hub/auto-pick', 'json', frozenset({'task_text'}))): 'subset',
    (('pages/ModelManager.tsx', 'PUT', '/api/v2/model-hub/auto-pick/settings', 'json', frozenset({'enabled'}))): 'exact',
    (('pages/MyData.tsx', 'POST', '/v1/accounts/delete-my-data', 'json', frozenset({'confirm', 'dry_run'}))): 'exact',
    (('pages/MyData.tsx', 'POST', '/v1/chat/export', 'json', frozenset({'format', 'session_id'}))): 'exact',
    (('pages/Notifications.tsx', 'DELETE', '/v1/a2a/notifications/${id}', 'none', frozenset())): 'empty',
    (('pages/Notifications.tsx', 'POST', '/v1/a2a/notifications/${id}/ack', 'empty', frozenset())): 'empty',
    (('pages/Notifications.tsx', 'POST', '/v1/a2a/notifications/ack-all', 'empty', frozenset())): 'empty',
    (('pages/OpsPage.tsx', 'POST', '/v1/ops/bots/${encodeURIComponent(botId)}/release', 'empty', frozenset())): 'empty',
    (('pages/OpsPage.tsx', 'POST', '/v1/ops/bots/${encodeURIComponent(botId)}/takeover', 'empty', frozenset())): 'empty',
    (('pages/OpsPage.tsx', 'POST', '/v1/ops/control/${encodeURIComponent(botId)}', 'json', frozenset({'action'}))): 'subset',
    (('pages/OpsPage.tsx', 'POST', '/v1/ops/control/${encodeURIComponent(botId)}', 'json', frozenset({'action', 'amount'}))): 'exact',
    (('pages/OpsPage.tsx', 'POST', '/v1/ops/lock', 'empty', frozenset())): 'empty',
    (('pages/OpsPage.tsx', 'POST', '/v1/ops/unlock', 'json', frozenset({'password'}))): 'exact',
    (('pages/OpsPage.tsx', 'PUT', '/v1/employees/${encodeURIComponent(botId)}/budget', 'json', frozenset({'cost_limit'}))): 'subset',
    (('pages/Reminders.tsx', 'DELETE', '/v1/reminders/${id}', 'none', frozenset())): 'empty',
    (('pages/Reminders.tsx', 'POST', '/v1/reminders', 'json', frozenset({'lead_minutes', 'repeat', 'run_at_local', 'title'}))): 'subset',
    (('pages/Routines.tsx', 'DELETE', '/v1/routines/${r.routine_id}', 'none', frozenset())): 'empty',
    (('pages/Routines.tsx', 'PATCH', '/v1/routines/${r.routine_id}', 'dynamic', frozenset({'cost_limit', 'cost_period', 'schedule_text', 'window_end', 'window_start'}))): 'dynamic',
    (('pages/Routines.tsx', 'PATCH', '/v1/routines/${r.routine_id}', 'json', frozenset({'e6'}))): 'subset',
    (('pages/Routines.tsx', 'PATCH', '/v1/routines/${r.routine_id}', 'json', frozenset({'auto_run'}))): 'subset',
    (('pages/Routines.tsx', 'POST', '/v1/routines', 'json', frozenset({'action_kind', 'action_text', 'agent_bot', 'auto_run', 'cost_limit', 'cost_period', 'name', 'schedule', 'schedule_text', 'timezone', 'trigger_type', 'window_end', 'window_start'}))): 'subset',
    (('pages/Routines.tsx', 'POST', '/v1/routines', 'json', frozenset({'action_kind', 'action_text', 'agent_bot', 'auto_run', 'confirm_duplicate', 'cost_limit', 'cost_period', 'name', 'schedule', 'schedule_text', 'timezone', 'trigger_type', 'window_end', 'window_start'}))): 'subset',
    (('pages/Routines.tsx', 'POST', '/v1/routines/${r.routine_id}/${r.enabled?"disable":"enable"}', 'empty', frozenset())): 'empty',
    (('pages/Routines.tsx', 'POST', '/v1/routines/${r.routine_id}/run', 'empty', frozenset())): 'empty',
    (('pages/Routines.tsx', 'POST', '/v1/routines/${r.routine_id}/skip-next', 'empty', frozenset())): 'empty',
    # import-share space_id 为可选归属字段（fe14：不传=全局旧行为，
    # 服务端验 membership）——同 o 批归属字段口径，exact->subset。
    (('pages/Routines.tsx', 'POST', '/v1/routines/import-share', 'json', frozenset({'share'}))): 'subset',
    (('pages/Routines.tsx', 'POST', '/v1/routines/settings/pause-all', 'json', frozenset({'paused'}))): 'exact',
    (('pages/Settings.tsx', 'POST', '/v1/voice/wake/listening', 'json', frozenset({'enabled'}))): 'exact',
    (('pages/Settings.tsx', 'PUT', '/v1/network/research', 'json', frozenset({'enabled'}))): 'exact',
    (('pages/Support.tsx', 'POST', '/v1/support/feedback', 'json', frozenset({'body', 'category', 'subject'}))): 'exact',
    (('pages/Support.tsx', 'POST', '/v1/support/tickets/${id}/close', 'empty', frozenset())): 'empty',
    (('pages/TasksE6.tsx', 'POST', '/v1/a2a/notifications', 'json', frozenset({'body', 'kind', 'title'}))): 'exact',
    (('pages/TasksE6.tsx', 'POST', '/v1/tasks/${id}/retry', 'empty', frozenset())): 'empty',
    (('pages/TasksE6.tsx', 'POST', '/v1/tasks/batch', 'json', frozenset({'action', 'status', 'task_ids'}))): 'subset',
    (('pages/TasksE6.tsx', 'POST', '/v1/tasks/batch', 'json', frozenset({'action', 'assignee_id', 'assignee_name', 'assignee_type', 'task_ids'}))): 'subset',
    (('pages/TimezoneForm.tsx', 'PUT', '/v1/a2a/settings', 'json', frozenset({'timezone'}))): 'subset',
    (('pages/VaultSection.tsx', 'DELETE', '/v1/vault/entries/${entry.id}', 'none', frozenset())): 'empty',
    (('pages/VaultSection.tsx', 'PATCH', '/v1/vault/entries/${editing.id}', 'json', frozenset({'agent_id', 'company_id', 'fields', 'label', 'space_id'}))): 'subset',
    (('pages/VaultSection.tsx', 'POST', '/v1/vault/entries', 'json', frozenset({'agent_id', 'company_id', 'fields', 'label', 'space_id', 'type'}))): 'subset',
    (('pages/VaultSection.tsx', 'POST', '/v1/vault/generate-password', 'json', frozenset({'length'}))): 'exact',
    (('pages/VaultSection.tsx', 'POST', '/v1/vault/strength', 'json', frozenset({'password'}))): 'exact',
    (('pages/Verification.tsx', 'POST', '/v1/verification/checklist/${item.id}/check', 'json', frozenset({'comment', 'run_id'}))): 'exact',
    (('pages/Workbench.tsx', 'DELETE', '/v1/memory/entries/${encodeURIComponent(id)}', 'none', frozenset())): 'empty',
    (('pages/Workbench.tsx', 'DELETE', '/v1/workbench/bots/${id}', 'none', frozenset())): 'empty',
    (('pages/Workbench.tsx', 'DELETE', '/v1/workbench/bots/${sel.id}/avatar', 'none', frozenset())): 'empty',
    (('pages/Workbench.tsx', 'PATCH', '/v1/workbench/bots/${bot.id}', 'json', frozenset({'pinned'}))): 'subset',
    (('pages/Workbench.tsx', 'PATCH', '/v1/workbench/bots/${id}', 'json', frozenset({'hidden'}))): 'subset',
    (('pages/Workbench.tsx', 'PATCH', '/v1/workbench/bots/${id}', 'json', frozenset({'group_id', 'pinned'}))): 'subset',
    (('pages/Workbench.tsx', 'PATCH', '/v1/workbench/bots/${rowRenameId}', 'json', frozenset({'name'}))): 'subset',
    (('pages/Workbench.tsx', 'PATCH', '/v1/workbench/bots/${sel.id}', 'json', frozenset({'hidden'}))): 'subset',
    (('pages/Workbench.tsx', 'PATCH', '/v1/workbench/bots/${sel.id}', 'json', frozenset({'color', 'job', 'model_id', 'shape'}))): 'subset',
    (('pages/Workbench.tsx', 'PATCH', '/v1/workbench/bots/${sel.id}', 'json', frozenset({'name'}))): 'subset',
    (('pages/Workbench.tsx', 'PATCH', '/v1/workbench/groups/${g.id}', 'json', frozenset({'folded'}))): 'subset',
    (('pages/Workbench.tsx', 'PATCH', '/v1/workbench/groups/${groupRenameId}', 'json', frozenset({'name'}))): 'subset',
    (('pages/Workbench.tsx', 'POST', '/v1/approvals-center/${a.id||a.approval_id}/${action}', 'empty', frozenset())): 'empty',
    (('pages/Workbench.tsx', 'POST', '/v1/workbench/bots', 'dynamic', frozenset())): 'dynamic',
    (('pages/Workbench.tsx', 'POST', '/v1/workbench/bots', 'json', frozenset({'brief', 'color', 'group_id', 'job', 'name', 'sentence', 'shape'}))): 'subset',
    (('pages/Workbench.tsx', 'POST', '/v1/workbench/bots/reorder', 'json', frozenset({'ids'}))): 'exact',
    (('pages/Workbench.tsx', 'POST', '/v1/workbench/groups', 'json', frozenset({'name'}))): 'exact',
    (('pages/Workbench.tsx', 'POST', '/v1/workbench/groups/reorder', 'json', frozenset({'ids'}))): 'exact',
    (('pages/Workbench.tsx', 'PUT', '/api/v2/agents/${encodeURIComponent(sel.id)}/model-binding', 'dynamic', frozenset())): 'dynamic',
}

#: 已删后端面的前端写调用点登记（遗留清理批5，Hughes 2026-12-21 批准
#: 删 a2b delegate / a2a usage）：console-src 仍在发这些请求（界面文件
#: 由界面负责人线串行清理，本批不动），后端路由已不存在。此表钉死
#: 「已知已删」集合：调用点消失须同步删登记（覆盖测试变红），后端
#: 路由复活也变红；绝不把它们混回 WRITE_CALLS 冒充接通。
REMOVED_WRITE_CALLS: set[Site] = {
    (('pages/Approvals.tsx', 'POST', '/v1/a2b/delegate', 'json', frozenset({'from_bot', 'reason', 'title', 'to_bot'}))),
    (('pages/Usage.tsx', 'POST', '/v1/a2a/usage/caps', 'json', frozenset({'bot_id', 'cap_usd'}))),
    (('pages/Workbench.tsx', 'POST', '/v1/a2b/delegate', 'json', frozenset({'from_bot', 'reason', 'title', 'to_bot'}))),
}

#: 通用 helper 的变量路径调用点（文件，调用名）：路径是形参，无法静态比对；
#: 钉死集合本身——新增通用 helper 而不登记，覆盖测试即变红。
#: （``lib/api.ts`` 的 ``act()`` 与 ``lib/ui.tsx`` 的 ``Actions``、
#: ``Settings.tsx`` 的 ``post()`` 属文件头所述的通用触发器，不逐项比对。）
VARIABLE_CALL_SITES: set[tuple[str, str]] = {
    ('api.ts', 'api'),
    ('auth.ts', 'fetch'),
    ('lib/api.ts', 'api'),
    ('lib/ui.tsx', 'act'),
    ('lib/ui.tsx', 'api'),
    ('pages/GovernancePage.tsx', 'api.post'),
    ('pages/Settings.tsx', 'api'),
    ('pages/VaultSection.tsx', 'api'),
    ('pages/Workbench.tsx', 'api'),
}


def _check_entry(site: Site, mode: str) -> None:
    """按档位比对一个已登记的写调用点。"""
    rel, method, path_template, kind, keys = site
    label = f"{rel} {method} {path_template}"
    if mode == "empty":
        # E24: 空体调用可对应多个签名不一致的路由（如 skills enable 有可选
        # 模型、disable 无体）——判据是每条命中路由都接受空体（无必填），
        # 而不是签名必须一致；有体调用仍走 _resolve 的一致性要求。
        assert not keys, f"{label}：empty 档位要求空体，扫描却解析出键 {sorted(keys)}"
        matches = _resolve_matches(method, path_template)
        assert matches, f"{method} {path_template} 在后端路由表里不存在"
        for route_path, (model_name, _fields, required) in matches:
            assert not required, (
                f"{label} 发空体，但后端 {route_path} 的 {model_name} "
                f"有必填字段 {sorted(required)} —— 空体会被 422。"
            )
        return
    model_name, fields, required = _resolve(method, path_template)
    if mode == "exact":
        assert model_name is not None, f"{label}：后端无体模型，exact 档位无从比对"
        assert keys == fields, (
            f"{label} 的请求体键集与后端 {model_name} 字段集不一致：\n"
            f"前端发送：{sorted(keys)}\n后端接受：{sorted(fields)}"
        )
    elif mode == "subset":
        assert model_name is not None, f"{label}：后端无体模型，subset 档位无从比对"
        dropped = required - keys
        unknown = keys - fields
        assert not dropped, (
            f"{label} 的请求体缺少必填字段 {sorted(dropped)} —— 后端 {model_name} "
            f"要求这些字段，但控制台从没发出去过。\n"
            f"前端实际发送：{sorted(keys)}\n后端接受：{sorted(fields)}"
        )
        assert not unknown, (
            f"{label} 发送了后端 {model_name} 不认识的字段 {sorted(unknown)} —— "
            f"会被 422 或静默忽略。\n"
            f"前端实际发送：{sorted(keys)}\n后端接受：{sorted(fields)}"
        )
    elif mode == "dynamic":
        assert model_name is not None, f"{label}：后端无体模型，dynamic 档位无从比对"
        unknown = keys - fields
        assert not unknown, (
            f"{label} 可能发出的键里有后端 {model_name} 不认识的字段 "
            f"{sorted(unknown)} —— 会被 422 或静默忽略。\n"
            f"可能发出的键：{sorted(keys)}\n后端接受：{sorted(fields)}"
        )
        assert not required, (
            f"{label} 的后端模型 {model_name} 有必填字段 {sorted(required)}，"
            f"但前端按需拼体、任意子集都可能发出 —— 必填字段可能缺席导致 422。"
        )
    else:  # pragma: no cover - 档位拼写错误应在开发期暴露
        raise AssertionError(f"未知比对档位 {mode!r}（{label}）")


@pytest.mark.parametrize("site,mode", sorted(WRITE_CALLS.items()))
def test_frontend_sends_what_backend_accepts(site: Site, mode: str):
    """前端请求体键集按档位与后端请求模型一致（见文件头判据）。"""
    sites, _ = _scan_write_calls()
    assert site in sites, (
        f"对照表登记的写调用点在 console-src 里找不到了：{site} —— "
        f"前端已改，表须同步更新（或该调用已删除）"
    )
    _check_entry(site, mode)


def test_the_gate_is_not_vacuous():
    """自检：门禁必须有内容可查，否则它就只是个装饰。

    与 contracts 门禁同源 —— 一个守空集的守卫比没有守卫更危险，因为它让人以为
    这里有人看着。
    """
    assert WRITE_CALLS, "对照表是空的 —— 门禁什么也没在守"
    sites, variable = _scan_write_calls()
    assert not (set(WRITE_CALLS) & REMOVED_WRITE_CALLS), (
        "同一调用点同时登记在 WRITE_CALLS 与 REMOVED_WRITE_CALLS"
    )
    assert set(WRITE_CALLS) | REMOVED_WRITE_CALLS == sites, (
        "扫描出的写调用点与对照表不一致：\n"
        f"未登记的新调用：{sorted(sites - set(WRITE_CALLS) - REMOVED_WRITE_CALLS)}\n"
        f"已失效的旧登记：{sorted((set(WRITE_CALLS) | REMOVED_WRITE_CALLS) - sites)}"
    )
    assert variable == VARIABLE_CALL_SITES, (
        "变量路径调用点集合变了：\n"
        f"新增：{sorted(variable - VARIABLE_CALL_SITES)}\n"
        f"消失：{sorted(VARIABLE_CALL_SITES - variable)}"
    )
    routes = _live_routes()
    assert len(routes) > 700, (
        f"路由表只解析出 {len(routes)} 条 —— 遍历可能漏了挂载子应用（见 _live_routes 注释）"
    )
    assert ("POST", "/v1/chat/stream") in routes, (
        "路由表里找不到 POST /v1/chat/stream —— 遍历已失明"
    )


@pytest.mark.parametrize("site", sorted(REMOVED_WRITE_CALLS))
def test_removed_write_calls_backend_route_absent(site: Site):
    """已删面登记的后端路由必须确实不存在（复活即变红，逼重新登记档位）。"""
    _rel, method, path_template, _kind, _keys = site
    assert not _resolve_matches(method, path_template), (
        f"{method} {path_template} 已在后端复活 —— 请从 "
        "REMOVED_WRITE_CALLS 移回 WRITE_CALLS 并登记比对档位"
    )
