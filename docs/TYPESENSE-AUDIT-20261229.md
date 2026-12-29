# Typesense 审计登记 2026-12-29

对象：typesense/typesense（队列第五轮后受限只学名单，未编号，约 2.7 万星），静态审计公开页/README。
许可证：LICENSE.txt 原文 GPL-3.0（服务端强 copyleft），受限只学设计、不拿代码、不绕；官方客户端库 Apache-2.0 与本批无关。未安装未运行未碰真实账号/数据，无外部克隆。贸易只是贾维斯其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离（它 scoped key 靠嵌入 filter，贾维斯服务端钉 Space 过滤）、无默认模型、花费上限、记忆溯源、遥测默认关、混合检索 alpha/集合绑定判定（Weaviate/Chroma 批）。
- 缺且值得学（已落地）：容错判定唯一权威 `search_value.judged_typo_tolerance/typo_search_may_run`——num_typos 上限 2；容错额度随词长缩放（≤3 字符零容错，一字之差即另一词；4–7 至多 1；≥8 至多 2）；全短词还要求容错直接拒绝，绝不悄悄放宽成噪声匹配；前缀只限末词（边打边搜）且末词至少 2 字符，1 字符前缀匹配半个索引拒绝；Space 过滤未钉永不搜；垃圾读 None。
- 不学：GPL 服务端整套当第二搜索权威、Cloud 托管默认面、内存索引当持久化、curation 人工钉顶当相关性、基准分当召回证据。
- 登记触发：scoped 搜索令牌判定（嵌入过滤不可放宽+过期有界）、同义词展开判定、drop_tokens 阈值判定、分面计数上限判定，待真搜索接通。

## 嘲讽还账（60 法，每完成必带）
- 法2 他们有的：容错即时搜索真跑、边打边出结果、单二进制装上就能搜；贾维斯判定本批还账，真搜索没接主人日常仍欠，还账标准真索引真查带 Space 过滤给 Hughes 看。
- 法1 旧毫米：约 2.7 万星真发布 vs CI 红/真后端没接/Windows 没验/正式包没有/Release 为零——全欠，黑粉顶死盯着。
- 法29 任一活抽查：搜一份文件与订机票管日程陪聊天同级，哪件都没真接通，贸易不单列。

## 验证
守卫先红 ImportError 后绿 4；窄回归 typesense+pgvector+lancedb 12 passed（--noconftest 标注，终态以 CI 为准）；ruff F,E9 净。
未验：CI 终态、全量 conftest、真 Typesense/真搜索、Windows 真机、Hughes 目检。
