# CONTEXT-CHECK-D 20261227

范围：上下文残留 exact/secret/无界/一致性；a/b/c 已判定面未重做，探针只临时目录先实证。判定仍归唯一权威 `src/common/context_value.py`（主体折叠委托 `principal_names`，secret 形委托 `session_value`）。

## 真缺陷与修复
1. 主体分裂/保留名：`human:alice` 与 `alice`、NFD/NFC 是两个影子画像，`role:admin` 照存。现 `judged_principal_id` 委托 principal 权威折叠，保留 `role:`/`principal:`/`__unassigned__` 拒绝；personal_context 全部主体面、compression 主体面同判。
2. 隐形 id：CGJ/变体选择符后缀过 `bounded_id`，NFD/NFC 分裂，保留拼写照收。现 NFC + 隐形/保留拒绝；`judged_text_or_none` NFC 折叠键名。
3. 规范化重复/列表重复：UserProfile facts/relationships 重复键后者胜、interests 重复呈现。现首行胜、列表去重保序。
4. 嵌套敏感变体：画像值 `cookie`/`session_id`/`otp`/`bearer` 照存，`"a "`/`"a"` 重复后者胜。现预清洗敏感段丢弃、规范化重复首行胜（`author` 合法保留）。
5. 未来时间戳：远未来 `updated_at` 照呈现。现 `judged_epoch` 只认过去 +300s 容差。
6. 原文 TTL 篡改：远未来 created/expires 使原文永生且淘汰免疫。现 `original_entry_times_ok` 一致性（created 过去、expires 在 created 后且 ≤30 天），get/evict 同判，`chars` 须 exact int。

## 验证
- 守卫 `tests/test_context_check_d_20261227.py` 先红 6 后绿 6 passed。
- 窄回归守卫 + a/b/c + personal **47 passed / 3 红**为 AUDIT_DB_PATH noconftest 环境，stash 基线同红已核（`--noconftest` 高载标注，终态以 CI 为准）。
- ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 headroom/账号。
