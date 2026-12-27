# 聊天核查续批 c 2026-12-27

范围：聊天残留面——双引擎 chat-nav 适配
envelope/build/unwrap/client/sidecar/judge + 网关
resolve_open_view verdict 回填。chat-check
20261226/20261227 聊天落库/附件/搜索判定、
open-check 文本/页面判定、session-check-f chat
存量行未重做；存量坏行不回写不删（Hughes 已批删
坏行，须备份+清单+CI 绿轮）。探针只临时目录、
假 secret 先实证全中。

## 真缺陷与修复

判定扩唯一权威 `src/common/chat_value.py`
（`chat_nav_envelope_space`/`chat_nav_method_or_none`/
`chat_nav_params_or_none`/`chat_nav_error_parts`/
`chat_nav_verdict_or_none`），信封/params/error 委托
`failure_value` 不另立副本，TS 核不动仍为导航唯一
判定权威。

1. 容器 space repr（含 secret）进 IPC 信封、十万字
   space 照收、evil str 子类照收。现有界单 token，
   垃圾读 `global_legacy`，显式垃圾 space 在 build
   拒绝（ChatNavMissingSpaceError）。
2. unhashable method 崩、未知 method 原样回吐、裸串
   params 崩、secret 键 params 原样进请求。现全判定
   fail-closed 中性报错，secret 键丢弃。
3. 非映射 response 崩 unwrap、容器 error repr 回吐、
   `ok="false"` 含糊。现 exact dict + ok 真 True/False，
   拒绝只认已知 reason 且 message 固定文案（TS
   unknown_method message 会回吐 method，不骑行），
   params 清洗。
4. transport/sidecar 异常原文回吐、垃圾信封触达
   sidecar、非映射/缺 outcome 崩。现只留类型名，
   垃圾请求零触达 sidecar，outcome 形状判定。
5. **verdict 回填未判定：无打开意图/无命中照导航、
   篡改 page_id 跳错页、page_index=-1 回绕、额外
   secret 键骑行**。现只认 TS 真发精确形状
   {matched,page_id,page_index} 且与 staged facts
   （has_text/open_hint/page_hits 首命中）一致，垃圾
   中性 contract 拒绝，零导航不编造 no-match。

## 验证

守卫先红 4 后绿 4 passed（rebase 后复跑见 journal；
`--noconftest` 高载标注，终态以 CI 为准）；窄回归
见 journal。ruff F,E9 净；premerge 见 journal。

如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真模型/真账号。
