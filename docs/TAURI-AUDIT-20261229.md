# TAURI-AUDIT-20261229（队列 100）

对象：tauri-apps/tauri，约 11.4 万星（队列快照），Rust 核心 + 系统 WebView 桌面/移动壳。
许可证核实（公开源多源）：代码 MIT / Apache-2.0 双许可，可直接用保留声明；logo 单独 CC-BY-NC-ND 不拿。本批只学设计未复制代码，未安装未运行未克隆未碰真实账号。贸易只是其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/对外必问、Space 隔离、无默认模型、花费上限、遥测默认关、localhost 绑定、控制台形状锁定（桌面三区/手机 Companion）、吉祥物定版、签名证书延后自用口径。
- 缺且值得学（已落地）：v2 Permissions/Capabilities/Scopes——capability 把命名权限绑到确切窗口，无 capability 的窗口完全无 IPC，allow/deny 并集且 deny 生效，scope 限定已授权限可触范围。落地 `desktop_value.judged_shell_capability/shell_capability_may_invoke` 唯一权威，比上游更严处：窗口标签确切不许 glob 授权、远程来源永不调原生命令、无界 scope 拒绝、垃圾读 None 永不调用。
- 不学：整套 Rust 壳当第二桌面权威（形状 Hughes 锁定、正式包未过门）、系统 WebView 版本漂移当默认面、插件目录整包（30+ 插件逐个审）、远程 URL capability 授权原生命令、logo 品牌资产。
- 登记触发：真桌面壳选型时 capability 文件生成判定、updater 签名更新判定、sidecar 进程准入判定、deep-link 唤起判定，待正式包/Windows 真机阶段。

## 嘲讽（60 法，每完成必带，含干活方式）
法2 人家 11 万星三端安装包真发布、capability ACL 生产真跑，贾维斯判定本批还账、真桌面壳没接主人日常；法1 对 CI 红/真后端没接/Windows 没验/正式包没有/Release 为零老四条全欠；干活方式：审计判定 journal 继续堆山、主线派单靠工人核队列防撞、ci-watch 回报欠账；法23 人家下载就装贾维斯下载点空气；法29 桌面壳与订机票陪聊天贸易同级，哪件都没真接通。七帽自嘲：付费客户不会为判定付钱，路边野狗看得出没安装包；承诺本批只交判定不冒充真壳，盲抽自验=守卫 glob/远程/无界垃圾用例。
