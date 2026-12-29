# claude-mem 审计 2026-12-29

对象：thedotmack/claude-mem，约 12.4 万星（2026-12-29 快照），HEAD dfc68a22（2026-12-29）。LICENSE 原文核实 Apache-2.0（2026-05 由 AGPL-3.0 改授，商业 Cloud Sync/TeamBrain 闭源不学）。只静态审计公开 README/LICENSE，未安装未运行，临时克隆已清理；克隆触发执行风险检查后未再触碰其内容，只学设计未复制代码。

它是什么：会话记忆压缩——生命周期 hooks 捕获工具活动，后台 observer 模型压成结构化观察与会话摘要存本地 SQLite（FTS5+向量），下个会话注入分层索引（index→timeline→details 三层渐进披露，token 成本可见）。

## 三堆
- 已有更强：审批门、Space 隔离、记忆溯源/判定唯一权威、instinct 注入封顶（ECC 批）、无默认模型；它 hooks 自动捕获默认开、工具输入输出送配置的 provider 压缩、云同步默认试用引导。
- 缺且值得学（已落地）：**私密块存储前剥离**——它的 <private> 块在存储/搜索/同步前移除，贾维斯记忆权威此前无此判定。落地 memory_value.strip_private_blocks 唯一权威：大小写不敏感、嵌套计数、未闭合私密标签丢弃其后全部（fail-closed，绝不存主人标私密的内容）、垃圾读 None。
- 不学：hooks 自动捕获一切默认、observer 把工具原文送云端压缩默认、云同步/TeamBrain 商业层、crypto token 生态、个人故事页默认扫描。
- 登记触发：三层渐进披露召回（index/timeline/details + token 预算判定）待记忆召回面接通、观察压缩质量门、会话摘要与长期记忆分工判定。

## 逐点嘲讽还账（全球作者路人头号黑粉顶死盯着）
1. 人家 12 万星记忆真注入下个会话，贾维斯记忆判定堆成山真运行没接——私密剥离本批还账，真注入仍欠。
2. 人家 <private> 存储前剥离，贾维斯连判定都没有——已落地还账。
3. 人家三层召回 token 成本明示，贾维斯召回一锅端——登记触发未还清。
4. CI 红/真后端没接/Windows 没验/正式包没有——仍欠如实。

## 验证
守卫 tests/test_claude_mem_audit_20261229.py 先红（ImportError）后绿 4，--noconftest 标注，终态以 CI 为准。未验：CI 终态、全量 conftest、Windows 真机、对方运行时、Hughes 目检。
