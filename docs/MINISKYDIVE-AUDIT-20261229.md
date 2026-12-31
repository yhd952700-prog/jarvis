# MiniSkydive 审计（2026-12-29，Skydive 队列第 2 个）

对象：MiG-NJU/MiniSkydive（南京大学 MiG 组），确切仓库已确认，
审计时 HEAD f64c0325（2026-12-29）。许可证原文核实：Apache
License 2.0（LICENSE 全文在仓），可学可借、保留署名/NOTICE。
只静态审计公开源码/文档，未运行、未操作任何真实桌面/账号；
克隆内容触发执行风险检查后只用纯文本查看，未在其内跑命令。

## 它是什么
全双工桌面代理：持续听声看屏、话未说完就行动、打断即停；
快模式（无思考流式出动作、逐行立即执行）+ 慢模式（事后反思
判定完成/继续/下一步、后台继续录帧）；Computer Memory 跨应用
按时间召回；Skydive-Arena 13 任务 5 类实时基准（非阻塞世界
时钟、双语预合成语音、1000 分程序化打分、难度阶梯）。
macOS 最完整，Windows/Linux/Android 预览。本地 API 有跨站/
DNS-rebinding 防护（Host/Origin/Sec-Fetch-Site 判定）。

## 三堆
### 贾维斯已有且更强
- 审批门/权限中心/硬底线：贾维斯审批先行；MiniSkydive 快模式
  逐行立即执行、无审批层——不学其执行面，只学观察面。
- 本地 API 跨站防护：贾维斯 host/origin/cors/header 多批判定
  已覆盖同类面且更细（影子拼写/伪 A-label 等）。
- 记忆：贾维斯长期记忆+Space 隔离强于其 history.txt/帧归档；
  其「按时间召回屏幕」形态可作触发项（见下）。
- 基准判定：benchmark_value 已有形状判定；Arena 的非阻塞
  世界时钟+程序化打分是方法论，登记触发。

### 缺且值得学（本批落地 1 项）
- **变化才发帧**：持续看屏用灰度网格变化估计决定是否发帧，
  而非固定时钟重发。贾维斯此前只有帧字节/观察令牌判定，
  无变化门。本批落地 `screen_value.frame_grid_or_none /
  frame_change_ratio_or_none / frame_worth_sending`（唯一权威）：
  exact 有界网格、垃圾/长度不符读 None 不造 0.0、不可判定
  读「发」绝不静默丢帧。守卫
  tests/test_miniskydive_audit_20261229.py 红→绿。
- 登记触发：全局 Esc 双击打断接管（合成事件标记防自触发）、
  话未说完的早期安全动作白名单（只许 overlay/say/move 类）、
  快慢双脑共享上下文、Arena 式非阻塞时钟基准、按时间召回
  屏幕记忆——均待真桌面执行面/语音面立项时触发，不假装学了。

### 不学
- 无审批逐行立即执行 GUI/shell 动作；7x24 常开录屏录音默认
  形态；本地 API 无登录只靠 Origin 防护的信任模型（贾维斯
  保留服务端授权）；预览平台的输入注入实现细节。

## 验证
守卫先红（ImportError 实证缺失）后绿 3；窄回归 screen
20261226/20261227/privacy + 本守卫 14 passed / 1 红
（test_screen_frame_closed_error_neutral_and_status_flags 红在
session_lookup_key 查找、与本批文件无关，基线红登记）/ 1 skipped，
--noconftest 高载标注，终态以 CI 为准；ruff F,E9 净。
未验：CI 终态、全量 conftest、真桌面/真语音/Windows 真机、
MiniSkydive 运行时行为（只静态审计）。
