# MASCOT-CHECK-D 2026-12-27

吉祥物残留核查续批 d。判定仍归唯一权威
`src/common/mascot_value.py`。影子身份/保留/填充/纯标点、
-0.0/float 界、collaborators/seen 前缀遮蔽、activity/
verdict evil 键与影子词、persist 影子段已由并行
avatar-check-e 先行合入，本批不重做，只补其残留。

## 真缺陷与修复（探针只临时目录先实证）

1. 分隔拆分 secret：`sk-|<token>`/`sk-/<token>` 绕 exact
   扫描照进 detail/payload。现相邻 token 窗口 compact
   同判（secret 片段预筛，`docs/guide: intro` 良性保留）。
2. 影子 secret 键名：`pass word`/`api key` 照骑 payload
   明文（全角 password 已由 avatar-e 折叠判定）。现
   squashed 影子判定丢弃，tokens_in/author 等
   typed-fact 键保留。
3. detail 未知前缀遮蔽：1000 个有效未知键遮住其后已知
   prompt（avatar-e 只越过坏键）。现未知条目封 991
   （预留 9 个已知键、总量仍 ≤1000）、已知键恒判定，
   扫描有界 100000；avatar-d 旧断言同步为
   总量界+已知键不被遮，tests 零删除。
4. verdict static/label 影子拼写：全角/同形
   static_badge、label_zh 照收为第二拼写。现拒绝；
   icon 全角折叠规范（avatar-e）保留。

## 验证

守卫 `tests/test_mascot_check_d_20261227.py` 先红 4 后绿 4
（rebase 到 avatar-e 后残留面复跑绿）；窄回归 mascot
首批/20261227/b/c/d + avatar 四批 + persist 61 passed /
1 红（detail 前缀遮蔽旧断言，批内同步后 avatar-d +
本批 9 passed），engine 80 passed（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；premerge
脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest
（稀疏树缺模块）、常驻旧树、Windows 真机、真账号。
