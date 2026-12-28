# SLACK-CHECK-B 2026-12-28

Slack 残留新形状核查。判定唯一权威 `src/common/slack_value.py`
（身份形状委托 `principal_names`、secret 形委托
`distill_value.secret_shaped`、公网 URL 委托 `callback_value`、
通用计数/游标/邮箱委托 `crm_value`，不另立副本）。
slack-check 20261226 已判定面未重做，探针只临时目录先实证。

## 真缺陷与修复
1. id/channel 第二拼写：编码/包裹/边缘/全角/human: 命名空间/
   注入字符/不可见填充照作第二身份。现一身份拒绝，
   U0123ABC/#general 保留。
2. ts 影子数字：全角/上标/前导零/远期照读。现规范 ASCII
   十进制、秒封顶 2100。
3. secret 正文：明文/拆分/编码 secret 照发照骑。现写面拒绝
   零调用、读面读空；100% coverage 散文保留。
4. extra/blocks：影子键绕保留字段、secret 键值照骑、已知
   布尔键假值字符串照发。现拒绝。
5. webhook 任意主机：任意 https 照收、正文发任意主机；
   response_url 任意主机骑行。现只认官方
   hooks.slack.com/services，发送前重判定（篡改零发送）；
   avatar 内网/metadata 不骑行。
6. 垃圾前缀藏真行、id 重复双计、user extra 原样含 token、
   interactive/webhook raw token 骑行。现有界扫描收集判定行、
   去重、secret 键值清洗。
7. evil 子类钩子、构造后篡改字段照发、应答无界/重复键/NaN、
   错误 body 回吐、签名影子时间戳、文件名穿越。现 exact
   类型、发送重判定、严格有界 JSON、规范时间戳、文件名判定。

## 验证
守卫 `tests/test_slack_check_b_20261228.py` 先红 10 后绿 10；
窄回归 slack 首批+b+channel-d+discord 31 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

## 残留/部署注意
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
自定义 webhook/response_url 拒绝须官方 hooks.slack.com；
secret 形正文拒绝发送。未验：CI 终态、全量 conftest、
常驻旧树、真 Slack 账号、Windows 真机。
