# metering-check-c 20261227
范围: 计量残留影子/隐形/一致性; metering首批/b、billing a-d已判定未重做。探针只临时目录先实证。
判定唯一权威 src/common/billing_value.py (影子字段委托 audit_value._shadow_fields, 影子词委托 principal shadow_fold)。
缺陷: 影子 status/outcome 字段藏 capped/cost/savings/enabled/tokens (cap 读未封顶); 影子 error_source 吞探针错误; cost>=cap 读未封顶+usage_ratio 谎报; savings 与自身成本/未知模型不一致照骑; 全角金额读垃圾; 影子 prefix_action 双前缀。
修复: metering_shadow_fields/metering_outcome_word 全面接线 (cap/savings/record/mock/error_source), exact+影子冲突 fail-closed (cap 冲突读 capped); reconcile_metering_cap (cost>=cap 必 capped, ratio 派生, 80% warning 带, 未知模型 cost_complete=False); reconcile_metering_savings (未知/缺成本/非 priced 读 unknown_price 无 savings, 双成本派生 baseline-actual round6 -0.0 归一); 金额 NFKC。
守卫 tests/test_metering_check_c_20261227.py 先红5后绿5; 窄回归 metering三批+billing四批+dual metering 39 passed --noconftest高载标注终态CI为准; ruff F,E9净; tests零删除。
残留: 存量坏行读面清洗不回写不删 (Hughes已批删, 备份+清单+CI绿轮)。未验: CI终态/全量conftest/常驻旧树/Windows真机/真账号。
