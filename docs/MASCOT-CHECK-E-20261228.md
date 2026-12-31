# MASCOT-CHECK-E 2026-12-28

范围：吉祥物残留新形状。mascot 首批/b/c/d、avatar a–f
已判定面未重做，探针只临时目录先实证全中。判定仍归
唯一权威 `src/common/mascot_value.py`，不另立副本。
24 家嘲讽常开，本批还账点：吉祥物身份换个大小写/编码
就是第二个、未来时间戳换个 skew 就钉死。

## 真缺陷与修复

1. **百分号词影子身份**：`alice%5fbob`/`pay%5finvoice`/
   `%61lice`/`alice%20bob`/`alice%2ealice` 照骑 id 与
   裸身份并存（f 只判编码分隔符/保留）。现任一有效
   `%XX` 编码拼写拒绝；裸 `%`（`100%`）、café/中文保留。
2. **大小写影子重复**：`alice`/`ALICE` 在 collaborators、
   seen_ids 各带一份，payload/detail 键大小写双份并存，
   `Prompt` 大小写变体藏已知 prompt 不被 exact 读者看见。
   现折叠去重保首形，payload 大小写重复键拒绝，detail
   已知键规范为小写 canonical。
3. **skew 未判定**：`past_epoch_or_none` 的 skew 为
   nan/inf/1e308 时远未来 epoch 读过去（吉祥物钉死
   completed、prune 失效），字符串 skew 崩纯判定。
   现 skew exact 数值、有限、0..86400，垃圾 fail-closed。
4. **活动徽章绕判**：presentation `activity_badge` 的
   icon/tone/animation/label/static 只查 substance，
   PUA 字形与 `agent.alice` 命名空间照骑，主徽章却走
   mascot_id 判定；`static_badge` 命名空间同样照骑。
   现活动字段同判（影子/同形/NFKC/canonical/mascot_id），
   static 加影子+mascot_id 判定。
5. **meta_seq 前导零**：`0001` 与 `1` 双拼写。现只认
   规范十进制。

## 验证

守卫 `tests/test_mascot_check_e_20261228.py` 先红 5 后绿 5。
窄回归与 ruff 见 journal（`--noconftest` 高载标注，
终态以 CI 为准）；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：编码/大小写影子
吉祥物身份今后拒绝/去重，垃圾 skew 读无效。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。

补充：id 内换行/制表折空格影子（`a\nb`→`a b`，单行
契约破，首批守卫实证红）同批拒绝，边缘空格仍 strip。
窄回归 mascot e/b/d + avatar c/d/e/f 38 passed
（`--noconftest`）；更宽一批 44 passed/10 红，红为缺
sidecar `duration-value-judgement.ts` 基线（引擎 ttl
判定）+ 上述换行项（已修，authority 守卫复绿）。
