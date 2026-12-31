# Docling 审计登记 2026-12-29（队列第120）

对象：docling-project/docling，约 72,566 星、252 releases，IBM Research 起源、LF AI & Data 托管。
许可证：代码 MIT（README License 节原文），可直接用保留声明；**模型权重许可另算**（README 明示 refer to model licenses），引入任何模型逐个核。本批只学设计未复制代码，未安装未运行。

## 三堆
- 已有更强：审批门/对外发送必问（它 CLI 直接抓 URL，贾维斯 URL 源须主人批准）、Space 隔离、无默认模型、花费上限、解析档位+页窗判定（MinerU 批）、遥测默认关、本地优先。
- 缺且值得学（已落地）：**文档转换准入判定** `document_value.judged_document_conversion/document_conversion_may_run` 唯一权威——格式/来源/导出精确拼写，URL 源未批准 `refuse_url_unapproved`，扫描件无 OCR `refuse_ocr_required`，模型许可未核 `refuse_model_licence`，引用溯源工作非无损 JSON 导出 `refuse_lossy_export`，垃圾读 None 永不转换。
- 不学：整套流水线当第二文档权威（待真文档选型实测）、模型权重默认下载、MCP/API server 默认开、VLM 默认面、基准分当可靠性。
- 登记触发：版式/阅读顺序置信判定、表格结构完整性判定、图表转表出处标注、chunk 边界保表判定，待真文档流水线接通。

## 60法嘲讽（每完成必带）
法2 人家几十种格式真转、版式阅读顺序表格真恢复，贾维斯真文档流水线没接只有判定——判定本批还账，真接线欠，还账标准真 PDF 转出带出处结构给 Hughes 看。
法1 约7.3万星252版 pip 装上真跑 vs CI 红/真后端没接/Windows 没验/正式包没有/Release 为零——全欠。
法30 「真后端版」数据住浏览器，人家本地真跑敏感文档不出网。
法29 抽一件活：抽读一份合同 PDF 标出处——贾维斯没接（贸易只是其中要干的活，同级不单列）。
