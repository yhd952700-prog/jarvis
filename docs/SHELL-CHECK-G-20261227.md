# SHELL-CHECK-G 2026-12-27
范围：shell_value exact/secret/无界残留；前六批已判定面未重做，探针只临时目录先实证。
真缺陷：evil str/list/dict/float 子类钩子造 human/bash、metadata evil dict 隐藏 password、secret 值骑行、无界/深嵌套 metadata 崩、evil argv 绕 forbidden、sandbox property 崩回吐、evil fields dict 崩。
修：唯一权威 src/common/shell_value.py 全 exact 类型、metadata 有界深度/节点 secret 剥离、argv 垃圾 fail-closed、sandbox 只读实例字典。
守卫 tests/test_shell_check_g_residual.py 先红3后绿4。存量坏行不回写不删。CI/全量/常驻/Windows/真账号未验。
