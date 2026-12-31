# BEARER-CHECK 20261227（持有令牌核查）

范围：Bearer/Authorization 呈现与配置残留面。token-check-b
（bearer 内嵌空白/超长、签发/内省/吊销/pairing）与 jwt-check
（严格段/弱 HS/配置快照）已判定面未重做。探针只临时目录先
实证全中，判定仍归唯一权威 `src/common/token_value.py`。

## 真缺陷与修复

1. **重复令牌头冲突过闸**：重复 `Authorization` /
   `X-Jarvis-Token` 不同值过 HostGuard 200，下游
   `Headers.get` 先写胜出静默吞第二头，与前置网关读法可
   不一致（令牌歧义）。现四令牌头（authorization /
   x-jarvis-token / x-liuhao-token / x-jarvis-metrics-token）
   入冲突名单，同值重复仍放行。
2. **metrics 弱令牌照收**：`JARVIS_METRICS_TOKEN=x`（1 字符）
   即可抓取；呈现面手写 `startswith+[7:]` 与 policy 口径
   漂移。现配置与呈现全走 `shared_secret_or_none` /
   `bearer_token_or_none`（至少 16 字符、无空白控制符），
   弱配置读禁用 fail-closed 并在提示里写明。旧测试夹具
   `ci-test-token`（13 字符）配套改长。
3. **限流身份口径漂移**：手写 `startswith("Bearer ")` 让
   lowercase/双空格令牌（policy 接受）退 IP 桶，可换桶绕
   主体限流。现走 `bearer_token_or_none` 唯一权威。
4. **X 客户端垃圾令牌**：容器令牌 `AttributeError` 崩；
   空格/CRLF/10 万字符令牌照存进 Authorization 头。现走
   `token_text_or_none`，垃圾读 `XNotConfiguredError`。

## 验证

守卫 `tests/test_bearer_check_20261227.py` 先红 5 后绿 5；
窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 本线文件净；tests 零删除（夹具令牌改长一处）。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）；弱 metrics 令牌的既有部署
今后抓取面禁用，须换 ≥16 字符令牌。

未验如实：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真 Prometheus 抓取、真 X 账号。
