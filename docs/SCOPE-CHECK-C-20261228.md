# SCOPE-CHECK-C 2026-12-28

范围核查续批 c。scope 首批/b 已判定面未重做，探针只临时目录
先实证全中。判定仍归唯一权威 `src/common/scope_value.py`，
secret 拼回委托 grant、secret 形状委托 session，不另立副本。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. **URL 路由键被标签权威误杀**：label 权威收紧（穿越/空段/
   驱动拒绝）后，tray 的闩路由 `http://127.0.0.1:19052/api/
   approvals/pending#<指纹>` 与 `/api/...` 全判无效，
   `unless_refused` 每轮抛错、审批队列恒读失败。路由键是闩
   身份、从不作路径打开，现本模块自有规范化：NFKC/Zs 折叠
   一身份，控制/隐形/私用/非字符/纯标点/行首组合标记拒绝，
   URL 拼写保留。
2. **编码/标点拆分 secret 照闩**：`%73k-`、双编码、实体
   `&#115;k-`、`s.k-`、`ghp,` 此前靠标签拒绝才没闩，路由
   自有判定后须自判：grant 拼回 + 百分号/实体解码副本扫描。
3. **clean 垃圾 now 无天花板**：`now=nan/inf/垃圾` 读无天花板，
   篡改远未来闩整份存活。现垃圾 now fail-closed 空表。
4. **refusal 否定误闩/变体漏判**：`no longer lacks the admin
   scope` 照闩 60 秒，大小写/连字符拼写漏判，`scopes` 复数
   子串误中。现词级判定：否定窗拒绝、casefold/连字符折叠、
   词界精确短语。
5. **嵌套绑定提权**：外层 `can_administer=False`，内层显式
   True 或 global 默认省略都升管理。现嵌套 administer 封顶
   外层，降权照常。
6. **篡改绑定滑过跨 Space 拒绝**：绑定 scope 被篡改读未绑定
   后，runtime/terminal 都能在其内绑别的 Space。现篡改绑定
   在场即拒绝重绑。terminal 嵌套另守 bot/session 身份不切换。

## 验证

守卫 `tests/test_scope_check_c_20261228.py` 先红 6 后绿 6；
scope 三批 19 passed；消费面 runtime_scope_core + tray-b +
terminal-e + openmausbot_ports 30 passed（1 红为 `--noconftest`
AUDIT_DB_PATH 基线，设临时路径复跑绿；高载标注，终态以 CI
为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

## 残留/部署注意

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：嵌套绑定 administer 不再越外层，
篡改绑定内重绑拒绝，terminal 嵌套 bot/session 不切换，否定
拒绝句不再闩。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
