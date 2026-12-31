# GRANT-CHECK-G 2026-12-27

授权残留影子/前缀遮蔽/一致性核查续批 g。探针只临时目录先实证
全中，判定归唯一权威 `src/common/grant_value.py`。

## 真缺陷与修复
1. **保留/人类影子拼写**：全角/西里尔同形/组合标记拼写的
   `role:`/`principal:`/`__unassigned__` 照作 grant 身份，
   `ｈｕｍａｎ：alice` 与 `alice` 是两个身份。现 NFKD+同形折叠+
   去标记判定（只判不改存量文本）：影子保留名拒绝，影子
   `human:` 前缀归一同一主体；café/通配/purpose 合法面保留。
2. **前缀遮蔽**：consent map 前 10000 行垃圾/false、stored ids
   前 1000 行垃圾/重复，遮住其后全部真实 opt-out/授权身份。
   现扫描越过廉价行（总扫描封顶），实际判定行数与输出仍封顶，
   secret 扫描不无界。
3. **分隔拆分 secret**：`sk-/ <token>`、`sk-|<token>`、
   `sk-: <token>` 绕空格拼回扫描进 reason/evidence/id。现去
   分隔符拼写同判。
4. **填充误杀/垃圾 cap**：1000 空格填充的合法名被原始长度拒；
   垃圾 evidence cap 拒全部 evidence、天文 cap 扩宽。现原始
   扫描有界 4096、规范长度仍封顶；cap exact 钳制、垃圾读常量。

## 验证
守卫 `tests/test_grant_check_g_20261227.py` 先红 5 后绿 5。
窄回归 grant a-g+consent 四批+capability-d 104 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
