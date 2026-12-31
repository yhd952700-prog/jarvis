# cron-check-f 2026-12-27

范围: 定时残留影子/隐形/一致性形状; cron 首批/b/c/d/e 与 schedule a-g/scheduler 已判定面未重做, 探针只临时目录先实证全中. 判定仍归唯一权威 src/common/cron_value.py.

真缺陷与修复:
1. 非字符/组合标记影子拼写照进表达式; 空格拆分 secret 绕 exact 脱敏. 现 _clean_text 拒非字符与组合标记, compact 拼写同判 secret.
2. epoch -0.0 非规范形照存. 现归一 0.0.
3. verdict/facts/job evil-eq 键在 set/lookup 跑 eq 钩子崩判定. 现 exact str 键先判.
4. bool 事实垃圾 ("yes"/1) 读 False: 在场调度器判 noop/未运行/合成错误. 现 _tick_bool_fact exact bool, 垃圾 fail-closed (缺席仍 False, 生产者恒 exact bool).
5. error 事实 secret/巨字符串照读探针错误. 现只认有界异常类型名形状.

验证: 守卫 tests/test_cron_check_f_residual.py 先红 5 后绿 5; 窄回归见 journal (--noconftest 高载标注, 终态以 CI 为准); tests 零删除.
残留: 存量坏行不回写不删 (Hughes 已批删, 须备份+清单+CI 绿轮). 未验: CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号.
