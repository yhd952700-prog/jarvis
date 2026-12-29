# POLICY-CHECK-J 2026-12-28

范围: policy 残留新形状; a-h 已判定面未重做, 探针只临时目录先实证。
判定仍归唯一权威 `src/common/policy_value.py`, 命名实体委托 grant、
解码委托 protocol、filler 委托 path、敏感键委托 event, 不另立副本。
24 家嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复:
1. 实体/注入/边缘 claim/scope 第二账本: `alice&ampbob`/
   `alice&copybob`/`alice;bob`/`alice|bob`/`.admin` 照进 claim/scope
   集与裸名并存。现拒绝; `AT&T`/café/`read:write`/`svc.*`/`*` 保留。
2. 垃圾/重复前缀藏真条目: claim/scope/str_entries/prefix 只扫前
   1000 原始行, 1000 条垃圾/重复后的真条目永不入集。现有界扫
   10000 收集判定项至帽 1000, 垃圾/重复不吃帽。
3. 编码/Unicode 连字符 secret 照骑: `%73k-...`/`sk&#45;...`/
   `sk<U+2010>...` 照进 text/exact/single-line/bounded。现解码+
   连字符折叠同判拒绝; `fish & chips`/`100% coverage` 保留。
   filler 全隐形文本同拒。
4. canonical 第二拼写: Unicode 句点/全角斜杠/实体/百分编码/
   filler 段/NBSP 包裹读成不同前缀 beside 裸路径。现拒绝, 只剥
   OWS; `path_key` NFKC+句点/斜杠折叠同键。
5. bounded 影子/编码重复键 (`Name`/`name`, `a`/`%61`)、同义词
   secret 键 (jwt/database_url/access_key/auth_code/apikey2/
   password/api_key)、filler 值、超 JS 安全整数照注册。现拒绝;
   `token_count`/`country_code` 与安全整数保留。

验证: 守卫 `tests/test_policy_check_j_20261228.py` 先红 4 后绿 4;
窄回归 policy j/h/g/f/e/d/c/b2/guards/dot-path 73 passed
(`--noconftest` 高载标注, 终态以 CI 为准); ruff F,E9 净;
premerge 脚本不在稀疏树未跑如实; tests 零删除。

残留: 存量坏行不回写不删 (Hughes 已批删, 须备份+清单+CI 绿轮,
本线未删数据)。部署注意: 实体/注入 claim/scope、编码 secret、
filler 文本、第二拼写路径、敏感键 bounded 今后拒绝。
未验: CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
