# SAVINGS-CHECK-B 20261227

节省残留影子/隐形/一致性形状；首批（verdict kind nan/inf、value
容器/bool、tokens_saved、metering 天文 token）已判定面未重做。
判定仍归唯一权威 `src/common/savings_value.py`，影子字段委托
`audit_value._shadow_fields`，影子折叠委托
`principal_names.shadow_fold_text`。

## 真缺陷与修复
1. **影子 kind 绕过**：全角 `ｎａｎ`、零宽后缀 `inf` 不在拒绝表，
   照回 value 节省。现 kind 影子折叠同判，垃圾/缺失 kind 不再
   冒充 finite verdict。
2. **影子字段被藏**：全角 `ｖａｌｕｅ`/`ｎｅｇ_ｚｅｒｏ` 被忽略，
   真节省读未知/正零。现影子拼写读真值，exact+影子冲突
   fail-closed，未知键不骑行，evil 键不跑 eq 钩子。
3. **neg_zero 覆盖真值**：`value=5, neg_zero=True` 读 -0.0。
   现 neg_zero 只描述零值，非零冲突拒绝。
4. **非规范数字串**：全角/阿拉伯-印度数字串经 `\d` 照收，
   evil str 子类照过。现 exact str + ASCII 规范十进制串才解析。

## 验证
守卫 `tests/test_savings_check_b_20261227.py` 先红 5 后绿 5；
ruff F,E9 净。窄回归受稀疏树所限（相关 metering/auto_pick
测试不在稀疏 tests 内），`--noconftest` 高载标注，终态以 CI 为准。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
