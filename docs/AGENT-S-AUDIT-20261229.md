# Agent S 审计（2026-12-29，队列第 6 个）

对象：simular-ai/Agent-S，浅克隆 HEAD cfe4cd6 只静态读源码/文档（触发执行风险检查后纯文本查看，未在其内跑命令、未运行、未操作真实桌面/账号，临时克隆用完清理）。
许可证：LICENSE 原文 Apache License 2.0，可学可借保留署名；本批只学设计未复制代码，注释与本登记保留署名。

它是什么：桌面代理框架（S3 首超人类 OSWorld 72.60% 自述、S4 进化接口、桌面 app 三端签名包、本地 Ollama 私有模式）。核心件：grounding（OCR+模型坐标定位）、procedural memory、code agent 兜底、bBoN（多轨迹行为叙述+比较裁判选优）、OSWorld/WindowsAgentArena/AndroidWorld 基准。

## 三堆
- 已有更强：审批门/verify-before-click 观察令牌/预期元素复核（它坐标点击无同等令牌门）；Space 隔离与长期记忆；帧变化门（MiniSkydive 批已落地）；形状判定唯一权威。
- 缺且值得学（本批落地）：grounding 归一化坐标判定——模型输出 0..1000 坐标此前无判定权威，controller 还用 int() 强转（True->1、1.9->1、"5"->5 照进真实点击）。现 screen_value 唯一权威 grounding_point_to_pixel/judged_click_point，mouse_move/mouse_click 接线拒绝垃圾坐标。
- 不学：无令牌坐标直点、sudo 杀连接类环境脚本、云电脑默认形态、基准分数当可靠性。
- 登记触发：bBoN 多轨迹比较裁判（待真桌面任务面立项）、procedural memory 任务经验沉淀（与记忆线合并评估）、S4 接口进化（待技能进化面）、OSWorld 式桌面基准（待 Windows 真机验收面）。

验证：探针实证判定缺失+强转形状；守卫先红后绿 4；窄回归 screen 20261226/20261227/privacy+本守卫 14 passed/1 红/1 skipped（红在 session 查找、基线无关，--noconftest 高载标注）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
未验：CI 终态、全量 conftest、真桌面/Windows 真机、Agent S 运行时行为、Hughes 目检。
