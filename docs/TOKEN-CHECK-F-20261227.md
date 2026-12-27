# TOKEN-CHECK-F 20261227 令牌核查续批 f

范围：双引擎 search-tokens 判定契约
（`src/dual_engine/search_tokens_judgement.py`
envelope/build/unwrap/transport/sidecar/judge）。token-check-b
（JWT/bearer/配对）、c（邀请链接）、d（本地证明令牌）、
e（ops 令牌报告）已覆盖面未重做。探针先实证，守卫先红 5
后绿 5。判定扩唯一权威 `src/common/token_value.py`
（`judged_search_token_params`，余委托 e 批
judged_token_space/method、token_error_parts）。

## 真缺陷与修复

1. **容器 space repr 进信封**：`envelope_space_id({secret})`
   把 dict repr（含 secret）当 space，十万字照收。现判定
   有界单 token，垃圾读 global_legacy。
2. **build 崩/回吐/骑行**：unhashable method TypeError、
   未知 method 原样回吐、裸串 params ValueError 裸崩、
   secret 键 params 原样进 IPC。现判定 fail-closed 不回吐，
   secret 键丢弃；本域 `codes` 事实（逐字类别码，长文本
   超通用 1000 上限）单独判定保留，上限 200000 且只认
   int 列表，垃圾 codes 整批拒收。
3. **unwrap 崩/骑行**：非映射 response/error AttributeError，
   容器 error name/message repr 进抛错，拒绝 params 带
   secret 键骑行。现判定中性兜底，params 清洗，真拒绝
   仍 typed 带 reason。
4. **transport 异常原文回吐**：异常文本（含 secret）进
   SidecarUnavailableError，非 callable transport 同，
   非映射 response 崩。现只留类型名，非 callable 直接
   fail-closed。
5. **sidecar 面**：非映射 outcome TypeError 崩，容器
   space/method/params 骑行 IPC，异常原文回吐。现垃圾
   信封零触达 sidecar，malformed outcome 类型化
   unavailable，异常只留类型名；TS 拒绝映射不变。
   `judge()` 不再裸 `dict(params)`，裸垃圾进判定拒收。

## 验证

守卫 `tests/test_token_check_f_20261227.py` 先红 5 后绿 5；
回归 token b/c/d/e/f + dual ops token report +
dual search tokens 32 passed、2 红为 tools venv 缺
`regex` 既有环境（stash 前后同红，`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真 sidecar 分词。
