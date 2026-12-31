# CONTEXT-CHECK-G 20261228

上下文残留新形状；context a-f 已判定面不重做。判定仍归唯一权威
`src/common/context_value.py`（保留/命名空间委托 principal、变体委托
catalog、覆盖线委托 principal、词表委托 retention shadow_word、
敏感键委托 privacy 明文字段，不另立副本）。

真缺陷与修复（探针只临时目录先实证）：
1. 变体/覆盖线/命名空间身份照骑：`alice•bob`/`alice⁄bob`/`a̶lice`/
   `subject:alice`/`login:alice`/`human•alice` 照作 principal/identity/
   bounded/device 与裸名并存。现拒绝；alice.bob/mary-ann/café/AT&T/
   llama3:8b 保留，冒号 `human:` 归一保留。
2. 裸邮箱身份被拒：`alice@example.com` 被 secret 形状读成凭据。
   现裸邮箱保留，标注邮箱仍拒绝。
3. 包裹/leet 词表读错：`[lan]`/`l4n` channel 读 local，
   `[confirmed]`/`c0nfirmed` source 读 explicit。现读真词，垃圾仍默认。
4. 同义词/leet 敏感键照骑：`magic_link`/`invite_code`/`reset_code`/
   `passw0rd`/`s3cret`/`api-k3y` 照进 profile 值；`token_count` 被误删。
   现前者丢弃、后者保留，country_code/author 保留。
5. 列表垃圾前缀藏真行：1000 纯标点字符串吃光帽藏住 real。
   现宽扫 10000 只收判定行至帽 1000。
6. 大小写重复键并存：`Author`/`author` 两行。现一身份 first-wins。

验证：守卫 `tests/test_context_check_g_20261228.py` 先红 5 后绿 5；
窄回归 context a-g + personal-check 47 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
