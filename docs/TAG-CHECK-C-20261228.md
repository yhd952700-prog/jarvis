# TAG-CHECK-C 2026-12-28

标签残留新形状；tag 首批（git tag 面）/b（标签列表十面）已判定面未重做，探针只临时目录先实证。判定仍归唯一权威 `src/common/tag_value.py`（命名实体委托 grant 权威，knowledge 本地副本删除委托，publish/clickup 同面委托）。

真缺陷与修复：
1. 注入分隔/命名实体标签照骑：`alice;bob`/`alice|bob`/`<`/`>`/`?`/`#`/`,`、`alice&sol;bob`/`caf&eacute;`/legacy `alice&copybob` 此前照作标签，下游列表/日志一拆为二。现拒绝；`fish & chips`/`AT&T`/café/中文保留。
2. 命名空间标签形状：`bot:` 空 id、`bot:../alice` 穿越、`bot:alice/bob`、`bot:alice:bob` 第二身份照骑。现拒绝；`bot:alice`/`route_grade:light` 保留。
3. 大小写影子三计：Coder/coder/CODER 并存（model/knowledge 面早已折叠）。现权威 casefold 去重首拼写胜，dedupe=False 只保 exact 重复。
4. 垃圾/重复前缀藏真标签：权威只扫 1000 原始行，1000 垃圾/重复行藏掉 alice/bob；knowledge 本地副本同病，publish scan=100 同病。现扫 10000、exact 重复复用判定、廉价形状预筛，knowledge 委托权威删本地副本，publish 去 scan=100。
5. 参数未判定：chars=-3 truncate 切出 `abcdefg`、chars=0/bool 照骑。现 chars exact 1..4096、旗标 exact bool。
6. ClickUp 标签名第二判定：`alice;bob` 照骑、全角名不归一。现委托 tag 权威。

验证：守卫 tests/test_tag_check_c_20261228.py 先红 4 后绿 4；窄回归 tag b/c+publish 首批/b+medium-b 23 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删。部署注意：含 `;|<>?#,` 或命名实体的标签、空/穿越/双冒号命名空间标签今后拒绝。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
