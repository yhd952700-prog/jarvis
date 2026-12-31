# ADAPTER-CHECK-D 20261228 — GitLab 适配器判定

基线 integration `6e09016b8`。范围：GitLab 适配器本体
（首批基类、ClickUp、Figma、Trello、Discord、Slack 已判定
未重做）。探针只在临时目录先实证，判定归新唯一权威
`src/common/gitlab_value.py`（布尔/日期/Retry-After 委托
crm_value、secret 形委托 distill_value、路径转义归
path_quote、配置形状归 integration_value）。自托管 GitLab
合法，不锁官方主机；base_url 同源判定归基类既有权威。

## 探针实证真缺陷（基线全中）

1. **空应答假连接**：`{}`、null id、垃圾 id/username 照读
   CONNECTED。
2. **列表/解析崩整表**：dict/str 列表应答、namespace 字符串、
   author=None、assignees 混行照崩 AttributeError。
3. **读面骑行**：`is_admin="false"` 真值骑行、javascript:
   URL、容器 email、巨数字符串 duration、secret 描述与
   api_key 等凭据键照进 extra 且别名原对象。
4. **写面垃圾照发**：secret/容器标题、裸字符串 labels
   逐字拆、assignee 裸整数、垃圾 visibility/state_event/
   sort/search/min_access_level、假值字符串 confidential/
   squash、空更新、变量垃圾键/容器值照发外部服务。
5. **标识垃圾照作路径**：空/bool/容器/负数项目 id、
   `1;rm` iid、文件路径穿越、容器 ref 照发送。
6. **传输崩/无界**：垃圾 RateLimit 头 int() 崩、垃圾
   Retry-After float() 崩、重复 JSON 键末行胜、NaN 照收、
   应答无界读、错误体 secret 原样骑行、篡改令牌形状照发。

## 修复

- connect 须正整数 id + 真 username，否则 ERROR 拒绝。
- 读面：行表有界收集坏行跳过；文字/计数/URL/ssh URL/
  labels/assignees/extra 全判定清洗，extra 有界副本丢凭据
  键与 secret，is_admin 只认真 True。
- 写面：标题/描述/分支/visibility/state_event/布尔/日期/
  labels（裸串一个、逗号拒绝）/id 列表/变量（env 键名）
  全判定，垃圾零调用拒绝；空更新拒绝。
- 标识：项目/组正整数或 namespace/project 路径段判定，
  iid 等正整数，文件路径拒穿越/绝对，sha hex 或分支名。
- 列表参数：state/sort/order_by/visibility/search/scope
  （裸串一个）/min_access_level 枚举判定，裸字符串 state
  与 Enum 同判不再 AttributeError。
- 传输：发送前复判令牌形状（篡改零发送）；应答 16MiB
  有界、严格 JSON（重复键/NaN 拒绝）；RateLimit 头垃圾
  忽略不崩；Retry-After 委托 crm 判定；错误体 secret
  打码、异常只留类型名不回吐。

## 验证

- 守卫 `tests/test_adapter_check_d_20261228.py` 先红 4 后绿 4。
- 窄回归 adapter-d/c + trello + clickup-b **25 passed**
  （`--noconftest` 高载标注，终态以 CI 为准）。
- ruff F,E9 净；tests 零删除。

## 残留/部署注意

- 存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
  清单+CI 绿轮，本线未删数据）。
- 部署注意：垃圾写形状今后零调用拒绝；labels 带逗号
  拒绝；流水线变量键须 env 形；空更新拒绝。
- 未验：CI 终态、全量 conftest、常驻旧树、真 GitLab
  账号/自托管实例、Windows 真机。
- 其余具体适配器（Linear/PagerDuty/Shopify/Medium/GitHub/
  Stripe 等）另批。
