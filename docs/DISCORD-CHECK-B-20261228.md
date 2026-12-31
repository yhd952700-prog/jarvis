# DISCORD-CHECK-B 2026-12-28

范围：Discord 残留新形状；discord 首批与 channel a–e
已判定面未重做，探针只临时目录先实证全中。判定仍归
唯一权威 `src/common/discord_value.py`（标注委托 mascot
`_labelled_bad_text`、命名空间/空格 token 委托 mascot、
包裹边缘委托 principal、leet 保留委托 catalog、敏感键
委托 privacy 明文字段、影子词委托 retention
`shadow_word`，不另立副本）。24 家嘲讽按 Hughes 令常开
到变态真狠，本批还账点：标注 bank/pin 照骑正文、空格
token 第二身份照骑 webhook 名、params 敏感/影子键照骑、
包裹 error 词表假成功。

探针实证并修复：
1. 标注照骑：`my.pin.is.1234`/`my/pin/is/1234`/
   `magic_1ink <值>`/`credit sc0re 750`/`credit
   score750`/`pin code1234`/`信用分750`/`银行卡<号码>`/
   `magiclink<值>`/`taxid<数字>`/`sshkey<值>` 照进正文/
   描述/用户名/群名/选项/params/body 值。现 mascot 标注
   权威判定拒绝/读空；`token count 5`/`bank account
   explained`/`credit score explained` 散文与裸邮箱保留。
2. 名字第二身份照骑：`teacher account:alice`/`lead
   human密alice`/`team nu11`/`【alice】`/`alice•bob`/
   `account:alice` 照作 webhook 注册名与读面用户名/群名
   与裸名并存，`nu11`/`gl0bal_legacy` 照作 slash 命令名。
   现拒绝/读空（`discord_name_value` 接适配器名字面）；
   `Alice Smith`/`Ops Alerts`/café/裸邮箱保留。
3. params/body/extra 敏感与影子键照骑：`bank_account`/
   `pin_code`/`magic_link`/`credit_score`/`ssh_key`
   （含嵌套）、`4uthor` 旁 `author` 双骑照进 params/body，
   extra 保留 bank/credit 与被丢 author 的影子 `4uthor`、
   标注值照骑。现 params/body 拒绝、extra 丢弃首拼写胜；
   `author`/`token_count`/`country_code` 在 params/body
   保留。
4. error 词表假成功：`ok:"false"`/`【false】`/`f4lse`、
   字符串 code、影子键 `【code】`/`【message】` 信封读
   成功，包裹/leet false 读 True。现影子判定 fail-closed；
   `code:0` 与普通消息行不误判。webhook URL 前导零 id
   第二拼写照骑，现拒绝（snowflake 一身份）。

验证：守卫 `tests/test_discord_check_b_20261228.py` 先红
4 后绿 4 passed（与首批同跑 12 passed）；窄回归 channel
b/c/d/e 19 passed（`--noconftest` 高载标注，终态以 CI
为准；test_integrations 收集缺 requests_toolbelt 环境
模块，非本批引入）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：上述拼写今后拒绝/
读空/丢弃，散文与裸邮箱保留。如实未验：CI 终态、全量
conftest、常驻旧树、真 Discord 账号、Windows 真机。
