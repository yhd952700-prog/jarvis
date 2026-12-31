# VERSION-CHECK-D 2026-12-27

版本残留 exact/secret/无界形状核查（前三批已判定面未重做，
探针只临时目录先实证）。判定仍归唯一权威
`src/common/version_value.py`（secret 形委托
`session_value.secret_shaped_text`）；registry 版本判定收敛
委托同一权威，不另立副本。

## 真缺陷与修复
1. secret 形 local 段（`1.0+sk-…`）照进记录、百位数字段
   照收、Cf/Cs 文本照收。现 secret 形拒绝、Cc/Cf/Cs/Zl/Zp
   拒绝、数字段封 10 位；strict 版本段数封 8（原 60 段照收）。
2. `latest_version_name` evil list `__iter__` 造 `999.0.0`、
   无界列表整扫。现 exact list/tuple、封顶 10000。
3. `judged_counter_version(allow_text="false")` 垃圾旗读真；
   `judged_schema_version_text` maximum 垃圾崩、bool 当界。
   现旗只认 exact True、maximum exact int 有界。
4. 迁移包 `version` 1.9/True/"1" 经 `int()` 截断放行导入，
   垃圾 version 原文回吐错误。现 exact int 判定、错误不回吐。
5. 组织模板 schema/template version 事实 `int()` 同截断，
   TS 裁定前已造假。现 exact int 事实，垃圾读 caught/拒绝。
6. 存量格式 version True 冒充 1（approval binding /
   host-command allowlist / audit store `!= 1` 比较）。
   现 exact int。
7. registry `version_or_none/version_text_or_none` 自写
   packaging 判定绕过 secret/段长门。现委托 version_value。

## 验证
守卫 `tests/test_version_check_d_guards.py` 先红 5 后绿
5 passed；窄回归守卫+前三批 version 守卫 21 passed /
3 红为稀疏树缺 `.python-version` 等文件既有环境
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
