# LABEL-CHECK-G 2026-12-28

标签残留新形状（label 首批/b/c/d/e/f 已判定面未重做，探针只临时目录先实证全中）。
判定仍归唯一权威 `src/common/catalog_value.py` label/registry 面 +
`src/common/principal_names.py` identity_shape（填充集委托，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. Khmer 填充字形 U+17B4/U+17B5 照骑 label/registry：组合标记被 demarked
   影子折叠吃掉，`alice឴bob` 与裸名并存。现委托 principal
   `_INVISIBLE_FILLERS` 全集拒绝（其余填充字形此前已拒）。
2. 变体斜杠/反斜杠单 token 照骑：`..⁄evil`/`..∕evil` 穿越、
   `alice⁄bob`/`alice∕bob`/`alice⧸bob`/`alice⧵bob`/`alice╱bob`/
   `alice∖bob` 第二身份、`alice\bob` Windows 分隔（registry 早拒、
   label 照骑）。现单 token 拒绝，带空格排版（and ⁄ or）保留。
3. 变体句点/冒号/下划线照骑：`alice᛫bob`/`alice܁bob`/`alice‧bob`/
   `agent˸alice`（命名空间）/`aliceˍbob`。现入变体标点表同判。
4. CJK/«» 包裹保留字照骑：`«null»`/`「null」`/`『null』`/`〈null〉`/
   `《null》`/`【null】`/`«agent:alice»`。现 identity_shape core
   剥离集补齐括号，包裹普通词（«bonjour»/「中文」/【重要】通知）保留。

注入分隔（;|,?#）label 面保留标点是 principal-check-n 定版，未动。

## 验证
守卫 tests/test_label_check_g_20261228.py 先红 4 后绿 5；窄回归
label 首批/d/e/f/g + catalog 首批/b–i 64 passed、principal m/n
12 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。
存量坏行不回写不删。未验 CI 终态/全量 conftest/常驻旧树/Windows/真账号。
