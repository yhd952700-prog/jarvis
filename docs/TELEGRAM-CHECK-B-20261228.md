# TELEGRAM-CHECK-B 2026-12-28

Telegram 残留新形状核查（接管停线 telegram-check：停线时
未改代码，本批为首批实做）。判定唯一权威
`src/common/channel_value.py`（标注委托
`mascot_value._labelled_bad_text`、影子词委托 retention
`shadow_word`、id 委托既有 `telegram_target_or_none`，
不另立副本），`src/ai/channels.py` 只接线。channel a-e、
callback、owner、slack a-c、discord a-b 已判定面未重做，
探针只临时目录先实证全中。24 家嘲讽按 Hughes 令常开到
变态真狠，本批还账点：入站 id 第二身份、审批影子词表
读未知、外发/错误描述标注照骑、evil 容器崩与重复
secret 头。

## 真缺陷与修复
1. 入站 id 第二身份照骑：`0123`/`123.0`/`alice•bob`/
   `0`/`-0` 照作 sender/conversation 与裸数字 id 并存，
   外发 target 权威早已拒绝；第二身份 username 读空后
   无回退。现 sender/message 正数、chat 可负群 id 同判
   读空，标签判定后回退 first_name/sender id；
   `123`/`-100123` 群 id 保留。
2. 审批词表影子拼写读未知：`【approve】:id`/
   `appr0ve:id`/`a.pprove:id`/`approve：id` 回调与
   `【允许】 id` 文字关键词静默无效，包裹审批 id
   `【appr-9】` 照骑。现动词影子折叠读真词、分隔影子
   拼写同判，包裹/变体审批 id 拒绝；`superuser` 仍拒绝。
3. 标注照骑外发与错误描述：`my pin is 1234`/
   `magiclink<值>`/`credit score750`/`信用分750` 照发
   Telegram 正文，API error description 标注原样进
   RuntimeError。现外发拒绝、错误描述回落 unknown；
   `token count 5`/`bank account explained`/裸邮箱保留。
4. evil 容器崩与重复 secret 头：evil dict update 崩
   归一化、evil dict/str 头崩验签，大小写变体重复
   secret 头首个好值静默胜过第二个坏值。现 exact
   dict/str、重复头 fail-closed；fetch/_post 响应
   evil dict 同收紧。

## 验证
守卫 `tests/test_telegram_check_b_20261228.py` 先红 4
后绿 4。窄回归见 journal（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9；premerge 脚本不在稀疏树
未跑如实；tests 零删除。

## 残留/部署注意
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。上述拼写今后读空/拒绝/读真词，
散文与裸邮箱保留。未验：CI 终态、全量 conftest、常驻
旧树、真 Telegram 账号、Windows 真机。
