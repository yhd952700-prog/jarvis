# ThinkFlowLab/openSkydive 审计（2026-12-29，队列第 4 个）

Hughes 令全球热门万星逐个审计学能学的进贾维斯。只静态审计公开
源码/文档，未操作 Hughes 真实桌面/账号，未安装。注：一次网页搜索
结果未通过安全检查，其中的安装类内容未执行、未采用；审计改走
纯文本公开资料核对，外部仓库未克隆（如实登记，许可证以 GitHub
元数据 Apache-2.0 为据，未逐字核 LICENSE 原文——触发：后续同类
审计克隆时补核）。

对象：ThinkFlowLab/openSkydive，2026-12-15 建仓，约 504 星
（非万星，如实），v0.3.4（2026-12-28），macOS/Windows/Linux
三端安装器，Mac 未公证、Windows 未签名。语音/文字/MCP 驱动
桌面，任意模型含本地 Ollama/LM Studio，无障碍树+截图观察。

## 三堆

### 贾维斯已有更强
- 审批门：对方 Normal 默认可不问就跑终端命令/发消息，风险判定
  只看代理自述措辞、官方承认会漏；贾维斯四重闸默认全关、
  逐 Space 开、审批服务端裁定、对外发送永远先问。
- 隐私遮罩：对方历史本地不存截图，但远程模型调用可带截图与
  无障碍文本；贾维斯 screen_privacy 截图/OCR 前遮密码/银行卡/
  密钥/身份证，fail-closed。
- 急停：贾维斯 estop 冻结全部会话+修饰键清理；对方 Esc Esc
  停当前任务。
- 外部代理不可放松安全模式：对方有此设计，贾维斯闸门本就不
  接受模型自带参数开闸（allowlist 运维配置）。

### 缺且值得学
- 四模式 Act/Background/Dry run/Guide 显式区分：预览与指导
  绝不执行。本批落地判定（见下）。
- 触摸鼠标/键盘即暂停（Act 模式）；屏幕边缘蓝/琥珀状态光；
  按应用短笔记（上限封顶、确认检查永不读笔记）；成组已检
  计划执行前复核目标控件、按钮改名即拒；撤销输入先核目标。
  以上登记触发：桌面真机闭环批次时逐项落地，不在本批造壳。

### 不学
- Normal 默认不问跑命令/发消息、措辞式风险判定当主门；
  未签名安装器绕过系统警告的引导；Linux X11 限定与覆盖层
  进截图；58fps 全屏流默认上云模型。

## 本批落地
`judged_execution_mode`/`mode_may_execute` 唯一权威
（src/common/automation_value.py）：四模式精确拼写才判，
垃圾/变体/全角拼写读 None 绝不默认 act；只有 act/background
可执行。`automation.session.open` 接线：带 mode=dry_run/guide
拒开执行会话（mode_not_executing），垃圾 mode 拒（invalid_mode），
schema 增 mode 枚举。探针先证：改前无模式判定、tools 从不读
mode，传 dry_run 也会开真实会话。守卫先红（ImportError）后绿 4。
