# BADGE-CHECK 20261228

范围：表现判定徽标面（`presentation_verdict_or_none` 主徽标
icon/tone、animation_class、活动徽标 icon/tone/animation、
state、detail_keys）。mascot 首批/b/c/d/e、avatar a–f 已判定面
未重做；判定仍归唯一权威 `src/common/mascot_value.py`，
不另立副本。探针只临时目录先实证全中。24 家嘲讽按 Hughes
令一直开到他们嘲我们变态真狠，本批还账点：徽标换个拼写
就是第二个徽标、多词还能注入额外 class。

真缺陷与修复：
1. icon/tone 多词/影子拼写：`check mark`（拼接时注入额外
   CSS class）、`CHECK`/`ｃｈｅｃｋ` 大小写全角影子、
   `check!`/`✅`/`完成`/`llama3:8b`/`123`/`check_mark`
   照骑。现只认单枚小写连字符 token
   `[a-z][a-z0-9]*(-[a-z0-9]+)*`（cap 64，secret 形状仍
   经 mascot_id 判定）；`dot`/`check-2`/`very-good` 保留。
2. animation_class 同病：`mascot-anim-idle evil` 多词注入、
   `mascot-anim-IDLE`/`-idle!`/`mascot-anim-` 裸前缀/
   下划线/全角照骑。现只认
   `mascot-anim-[a-z][a-z0-9]*(-[a-z0-9]+)*`（cap 128）；
   `mascot-anim-waiting-input` 保留。主/活动徽标同判。
3. state 影子拼写：`ｉｄｌｅ`/`IDLE`/`idle now` 与枚举值
   并存照收。现只认枚举 token
   `[a-z][a-z0-9]*(_[a-z0-9]+)*`；`waiting_for_input` 保留。
4. detail_keys evil str 元素 eq 钩子可伪造键名。现 exact
   str 元素才判。

验证：守卫 `tests/test_badge_check_20261228.py` 先红 4 后绿 4；
窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9；tests 零删除。存量坏行不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：多词/影子
徽标 token 与状态拼写今后拒绝。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
