# JARVIS 正式包交付核对清单（门 4/4，2026-12-17）

基线 integration/jarvis-2.0 @ a593c820；本线分支 feature/formal-winbuild-20261217
（7ff1a7a1，冒烟补 /ui2/ 步）。未推送公开仓、未发 Release——合并后由协调员
统一同步触发 Windows CI 真编译，Release 须 Hughes 批准。

## 版本与签名口径
- 发行版本 2.0.0，真源 src/version.py APP_VERSION="2.0.0"，pyproject 同步；
  inject_installer_version.py --check 通过（实测）。
- CI 产物未签名（workflow 传 -SkipSigning）：SmartScreen 提示属预期，
  交付文案必须明示未签名，不得宣称已签名。自签名链（CN=LIUHAO GLOBAL、
  独立信任工具输 YES 导入）为本地出包路径，CI 正式包不走此路。

## 本地干跑证据（a593c820，Linux，2026-12-17 实测）
- build_release.py --verify-repro（venv-v6 解释器）：2773 项全一致 PASS；
  升级包 jarvis-2.0.0-upgrade.zip 15,192,149 字节，
  sha256 45441fb552a1db55cd8ddbb4a85b5c9bef571847e944e524bfc32c86bbacfe2f
  （探测包口径，无 runtime/，非正式交付哈希）；NSIS fixture exe 413,498 字节。
- manifest 对账：probe-manifest git_head=a593c82031b8…，repro-report verdict=PASS；
  JARVIS_RELEASE.json 自检 size/sha256/版本与回读 ZIP 一致，升级器 check exit 0。
- 密钥/联系方式扫描：升级包 1202 条目全扫，密钥模式 + WhatsApp 号 + 公司邮箱
  命中 0。开发路径扫描 1 处运行文件命中（src/workers/process_supervisor.py:44
  注释示例 /opt/jarvis/.venv，非本机路径泄漏；--strict-dev-paths 会判红，知悉）。
- ui2 必备：ui2-workbench/index.html、adapter.js 在升级包内；探测树 ui2 99 文件。
- 蛋形 ico：assets/jarvis.ico 与 packaging/assets/jarvis-app.ico 同哈希
  f0a13142…，7 档 16–256。tray 五态 idle/working/waiting/error/stopped
  各 7 档 ico 在 src/desktop/assets/tray/ 且随包。
- toolchain linux/windows 自检全 OK（powershell/iscc 标 Windows-only）。
- 测试：test_installer_required_files + test_version_consistency 24 passed。
- 干跑前置坑（已验证守卫有效）：脏树拒绝构建；系统 python 无 dist-info 中止；
  tools-venv 含 LGPL 包被许可证闸中止——正式干跑必须用 release venv（venv-v6）。

## 冒烟清单 12 项可执行性（smoke_payload.py，CI 内自动跑）
1 runtime_present 2 health 3 console_index 4 ui2_index（本线新增，核心门）
5 local_proof_pipe 6 local_proof_dacl 7 local_proof_token
8 local_proof_single_use 9 register_identity 10 identity_store_in_data_dir
11 restart_health 12 login（authenticated_dashboard/chat 为附加步）
核心门 = 2,3,4,5,6,7,8,9,10,11,12 全 PASS 才 exit 0。
install-manifest 12 项必备（stage_payload _INSTALL_REQUIRED_PATHS）与
workflow 的 ui2 文件核查同口径；runtime/python.exe、pythonw.exe、
START-HERE.txt 为构建生成，其余 9 项源树实测在位。

## 正式包交付核对（协调员合并后执行）
- [ ] 合并 feature/formal-winbuild-20261217 → integration，复核 HEAD
- [ ] 开源同步 opensource-sync.py：注意 SRC 指向 YHD-integration-2.0
      （当前 feature/accept-fixes @8050146f，非 a593c820）——同步前须把该仓
      切到合并后 integration 或改 SRC 指向 fwire-merge，--rev 写明合并提交；
      先 dry-run（密钥/联系方式扫描 0、差异清单人工过目）再 --push
- [ ] 同步后在公开仓 yhd952700-prog/jarvis 手动触发 windows-installer
      workflow（workflow_dispatch，version 留空=2.0.0），等全绿
- [ ] 下载 artifact jarvis-windows-installer，核对：
      Jarvis-Setup-2.0.0.exe 字节数与 SHA256SUMS.txt 一致（哈希位：____）
      JARVIS-2.0-workbench-single-file.html 哈希（哈希位：____）
      dist/payload/manifest.json 版本 2.0.0、install-manifest 12 项哈希齐
      dist/smoke-report.json 核心步全 PASS（含 ui2_index）
- [ ] 交付 Hughes 时明示：未签名、SmartScreen 点「更多信息→仍要运行」
- [ ] Release 发布须 Hughes 批准，未批准只交付 artifact 文件，不发 Release

## Hughes 真机验收步骤（约 15 分钟）
1. 核 SHA256：对照 SHA256SUMS.txt 核 exe 与单文件工作台哈希。
2. 双击 Jarvis-Setup-2.0.0.exe，SmartScreen「更多信息→仍要运行」（未签名预期）；
   确认安装目录与数据目录（D:\Jarvis / D:\JarvisData 或回退说明）。
3. 装完启动：直开控制台，无注册/登录墙，左侧只有 Jarvis 本体。
4. 连接模型填 Key 测试，或先跳过（聊天应诚实提示未连接，不假回复）。
5. 新建 Bot（名字+一句话职责+吉祥物），聊天发一句话应流式回复；
   重启后 Bot 与记录仍在。
6. 图标：桌面/开始菜单/托盘/卸载列表均为蛋形吉祥物；关窗口托盘驻留，
   托盘五态随状态变化，菜单可重开/停止/退出。
7. 卸载：默认保留数据目录；勾选删除数据则目录消失；快捷方式无残留。

## 阻塞/未验（不冒充）
- Windows 真编译本轮未跑（按分工合并后协调员同步触发 CI）；
  此前 CI 已全绿过（52MB exe，未签名），但 a593c820+7ff1a7a1 组合未验。
- 真机安装/托盘五态显示/SmartScreen 实际提示/升级回滚：待 Hughes 真机。
- opensource-sync SRC 仓分支错位（见上），同步前必须处理，否则会同步错基线。
