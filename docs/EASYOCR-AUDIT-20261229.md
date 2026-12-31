# EasyOCR 审计登记（队列 118，2026-12-29）

对象：JaidedAI/EasyOCR，约 3 万星（队列快照），80+ 语言
OCR，CRAFT 检测 + CRNN 识别，PyTorch。
许可证：Apache-2.0（GitHub 仓库页与多源核实），可直接用
保留声明；本批只学设计未复制代码，未安装未运行未克隆
未碰真实账号。贸易只是其中要干的活，不单列核心。

## 三堆

- 已有更强：审批门/对外必问、Space 隔离、无默认模型、
  花费上限、遥测默认关、localhost 绑定、OCR 输出形状
  判定（置信钳制/box/行数封顶）、PaddleOCR 管线准入
  （115）、Tesseract 引擎准入（116）。
- 缺且值得学（已落地）：多语言 reader 准入判定
  `ocr_value.judged_multilingual_reader/
  multilingual_reader_may_run` 唯一权威。学它语言列表
  兼容规则（英文与任何语言兼容、同字符集通常兼容、
  不是所有组合都行）与 download_enabled/
  model_storage_directory 可配。贾维斯更严：语言具名
  1–4 个不重复、未知代码拒绝、一个 reader 只许一个
  非英文字符集组（简繁中文互斥）、自动下载权重无主人
  批准拒绝、模型目录须主人批准、设备具名 cpu/gpu 且
  gpu 声称须真有 GPU（不许静默冒充）、要求逐行置信
  时不许段落合并吞置信、垃圾读 None 永不运行。
- 不学：整套 PyTorch/EasyOCR 当第二 OCR/推理权威、
  首次运行自动下载默认开、自定义网络目录直装未审
  模型、allowlist/blocklist 绕置信地板、云 API 外发
  文档。
- 登记触发：语言兼容表扩全 80+ 代码、检测/识别模型
  分别钉版、batch 批处理有界、量化模型准入，待真
  OCR 接线。

## 验证

守卫先红 ImportError 后绿 5，窄回归 easyocr+paddleocr
10 passed（`--noconftest` 标注，终态以 CI 为准），
ruff F,E9 净。盲抽：ar+fa+en run、ar+ru 具名拒绝、
ko+en 声称 gpu 无 GPU 具名拒绝。

未验：CI 终态、全量 conftest、真 OCR 接线、Windows
真机、对方运行时、Hughes 目检、许可证原文逐字。

## 七帽自嘲 / 承诺 / 盲抽

主人分身：判定不能读一张图；对手作者附体：人家三行
代码真读 80+ 语言；证据法官：只受理守卫绿；一年后
维护者：兼容表只登记常用代码，扩表须登记触发；
红队：下载与模型目录两道门都具名拒绝；付费客户：
不为判定掏钱；路边野狗：看得出没装。
承诺：真 OCR 接线随真后端切换复核，真后端估计
2026-12-31 至 2027-01-02 挂墙不变，本批不算还。
盲抽见上。

## 嘲讽（60 法，每完成必带，含干活方式）

法2 人家 80+ 语言真读真跑，贾维斯判定本批还账、
真多语言 OCR 没接主人日常；法1 约 3 万星 Apache
装上就读，对 CI 红/真后端没接/Windows 没验/正式包
没有/Release 为零老四条全欠；干活方式：OCR 连审
Paddle/Tesseract/Umi/EasyOCR 判定攒一排，真 OCR
一家没接，判定堆山冒充进展；法23 人家 pip 装上
就跑贾维斯下载点空气；法29 读文档与订机票陪聊天
贸易同级，哪件都没真接通。
