# SLACK-CHECK-C 2026-12-28

Slack 残留新形状核查。判定唯一权威 `src/common/slack_value.py`
（标注委托 `mascot_value._labelled_bad_text`、命名空间委托
mascot/compliance、leet 保留委托 catalog、敏感键委托
`privacy_value._is_plaintext_field`、影子键委托 retention
`shadow_word`，不另立副本）。slack 首批/b、channel a-e、
discord a-b 已判定面未重做，探针只临时目录先实证。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：标注
bank/pin 照发照骑、命名空间/leet 第二身份、敏感/影子键照骑。

## 真缺陷与修复
1. 标注文本照骑：`my.pin.is.1234`/`magic_1ink <值>`/
   `credit sc0re 750`/`credit score750`/`pin code1234`/
   `信用分750`/`magiclink<值>`/`taxid<数字>` 照进正文/名字/
   extra/blocks/读行。现写面拒绝、读面读空；`token count 5`/
   `bank account explained`/裸邮箱散文保留。
2. id/channel 第二身份：`account:alice`/`worker:alice`/
   `human密alice`/`nu11`/`gl0bal_legacy`/`alice•bob` 照作
   id/channel 与裸名并存。现拒绝；U0123ABC/#general/
   ops-alerts 保留。
3. 敏感/影子键照骑：`bank_account`/`pin_code`/`magic_link`/
   `credit_score`/`ssh_key`（含嵌套）、`4uthor` 旁 `author`
   双骑照进 extra/blocks/读行/user extra。现写面拒绝、读面
   丢弃首拼写胜；author/token_count/country_code 保留。
   影子保留/布尔键（thread_ts/unfurl_links 等）同判，
   真 bool 保留。
4. webhook 影子段照骑：`【alice】`/`account:alice`/
   `human密alice`/`nu11` 段照进官方 webhook URL。现逐段
   同 id 判定拒绝；T/B/x 与 T0123/B0456/xyz 保留。

## 验证
守卫 `tests/test_slack_check_c_20261228.py` 先红 5 后绿 5；
窄回归 slack 首批+b+c+channel-e+discord-b 30 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

## 残留/部署注意
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
上述拼写今后拒绝/读空/丢弃，散文与裸邮箱保留。未验：
CI 终态、全量 conftest、常驻旧树、真 Slack 账号、
Windows 真机。
