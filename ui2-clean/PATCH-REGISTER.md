# 补丁登记（Hughes 补丁治理令 2026-12-18）

规矩：禁无根因补丁叠加；禁消报错式全局拦截/隐藏异常/重复监听/未验证
兼容；每修复写根因 + 单测/集成回归；迁移备份验证可回滚、不清数据；
兼容层明用途/期限/退出；核心唯一权威不双写。本文件登记第一模块全部
改动的分类与证据，后续模块沿用此表追加。

分类：A 地基新机制 / B 根因修复 / C 兼容层（带退出条件）/ D 标识与文档

| # | 改动 | 类 | 根因/用途 | 验证 | 回滚/退出 |
|---|---|---|---|---|---|
| 1 | JarvisClean 命名空间 + register 拒覆盖 + auditIds | A | 全局散布、同名覆盖风险（save/KEY 双定义靠 IIFE 侥幸） | 静态审计：函数188无重名、id106无重复、观察器0；浏览器 auditIds=[] | 删地基 script 即回基线；后续模块只挂 JarvisClean.* |
| 2 | localStorage 迁移层（备份原文脱敏+schema标记+坏字段隔离） | A/C | 旧数据错型曾致主脚本死亡（connected_apps/disabled_apps 根因种子）；清理版各键裸 JSON.parse 无防护 | 根因/恶劣错型/坏JSON 三种子双端：数据保留、隔离计数、备份在位、幂等重载 | 原文备份键 `.pre-migration-20261218` 可手工回滚；不清任何旧键。兼容层退出：schema v2 全量覆盖且旧形状零出现后（后续模块评估）删归一化分支，备份键保留 |
| 3 | 稳定 ID 迁移（非UUID→UUID落盘、_legacyId、聊天重键、sessionId/parentAgentId补齐） | B | migrateIds 每载换新 id 不落盘，id 跨刷新漂移（实测 reload-diff） | 无点击重载 diff=0（r3 回归） | _legacyId + 备份原文可还原旧 id |
| 4 | companies 数组补齐 members/tasks/msgs/outputs/acts | B | companyHTML 直读 c.acts.length，旧空间缺字段即 pageerror（堆栈实证） | 恶劣种子点开空间零 pageerror | 备份原文在位 |
| 5 | adapter 同源判定（standalone不误连/网关自动live/?live显式/?api仅回环同源） | A | 清理版仅 ?live=1；预览误连与网关不自动连均有 Hughes 实拍前科 | candidate http 零/v1请求；source 回环自动live发 local-session；?live=0 零请求；坏 ?api 拒绝；file:// 演示 | 判定单接缝只在 adapter；回滚=恢复 ?live=1 一行 |
| 6 | 真/演示标识（features注册表+featureState+徽标） | A/D | 演示功能冒充真实是假状态红线；清理版仅4端点真接 | 徽标双端截图；featureState employees live/demo 随模式、models 恒 demo | 模块接回只改注册表 |
| 7 | renderPhone JarvisBudget 守卫 | B | 预算脚本在文件末尾，手机首渲染时未定义，console.error（堆栈实证） | 手机三场景 console.error=0 | 预算模块重做时随模块删除守卫 |
| 8 | 预算块 save/KEY 改名 saveBudget/BKEY | D | 同名定义静态审计误报、未来合并覆盖风险 | node --check 全 script 块；函数无重名 | 无行为变化 |
| 9 | build-candidate.py standalone 注入+不变量校验 | A | 单文件预览误连后端（Hughes 实拍） | candidate 零/v1请求；内联地基与源逐字一致断言 | 候选不覆盖固定名，等盘点+全回归 |

未做（防补丁叠加）：无全局 error 拦截、无 try/catch 吞异常掩盖
（迁移层 catch 均登记 report 并隔离数据，非隐藏）、无重复监听、
无双写（localStorage 仍唯一本地权威，live 模式不写本地员工数据）。
