# JARVIS 2.0 最终打包清单（2026-12-17，分片4/4）

基线 `integration/jarvis-2.0 @f8714d42`，分支 `feature/next-packaging-20261217`。
未合并 integration、未推送、未发布、未花钱。Linux 干跑证据与必须真机项严格分开，
干跑通过不等于 Windows 真机已验。

## 版本口径（核实结论）
- 产品代际是 JARVIS **2.0**；发行版本号统一 **1.0.0**，唯一真源
  `src/version.py: APP_VERSION="1.0.0"`，pyproject/frontend/iss/nsi 均为镜像/注入。
- `packaging/inject_installer_version.py --check` 通过（真源 1.0.0）。
- 本线新增守卫：`build_windows_installer.ps1 -Version` 与真源不一致即拒绝出包
  （升版先改真源+pyproject 镜像）。是否把发行号升到 2.0.0 是 Hughes/主线决策，
  本线不擅自改（改号影响升级判定与同名包区分）。

## 打包链盘点
| 环节 | 现状 |
|---|---|
| Windows 主链 | `packaging/prepare_release_venv.ps1`（按 requirements.txt 严格锁建 venv）→ `packaging/build_windows_installer.ps1`：env_guard → toolchain 自检 → console 正典 dist 校验 → `stage_payload.py` 组装 payload（src/config/console/**ui2-workbench**/scripts/runtime 离线 CPython+依赖/licenses/NOTICES/SBOM/图标/install-manifest 12 项哈希）→ 凭据检查 → `smoke_payload.py` → 清残留 → `verify_payload_clean.py` → `make_release.py` 升级 zip+清单 → Inno Setup 6 编译 `installer/jarvis.iss` → 自签名（最后一步）→ SHA256SUMS |
| Inno Setup | `installer/jarvis.iss`（1899 行）：D:\Jarvis + D:\JarvisData 分离、数据目录页、卸载默认保留数据、快捷方式=pythonw+jarvis_desktop.py app、证书不自动导入、[Files] 合规材料、MAX_PATH 预检。工具链钉死 ISCC **6**；本线删除 ISCC 5 回退候选 |
| NSIS 备链 | `installer/jarvis-setup.nsi`：Linux makensis 交叉编译，解压后 12 项必备核对 + Install-Jarvis.ps1 收尾。注意 NSIS 版要求 admin、注册表 HKLM，与 Inno 版 lowest/HKCU 口径不同——最终交付以 Inno 版为准，NSIS 只作交叉验证/备选 |
| Linux 可重现链 | `packaging/build_release.py --verify-repro`：探测树+升级包+NSIS fixture 两次字节一致（本线稀疏检出未跑全量，见下） |
| 图标 | 主图标 `assets/jarvis.ico` 与 `packaging/assets/jarvis-app.ico` 同哈希（sha256 f0a13142…），7 档 16–256，蛋形吉祥物；installer SetupIcon（构建时从 payload 复制到 build/assets，缺失则 iss 静默退默认图标——但 payload 必备检查已先行拦截）、卸载图标、开始菜单/桌面快捷方式、NSIS MUI_ICON/UNICON、窗口图标均指向它。托盘 5 状态（idle/working/waiting/error/stopped）各有 7 档 ico 在 `src/desktop/assets/tray/`，随 src 入包；缺资产时圆点占位兜底。吉祥物 13 状态是工作台内状态，与托盘 5 状态是两套口径 |
| 证书信任 | 自签名 CN=LIUHAO GLOBAL，有效期 2026-12-14→2036-12-11，SHA-256 指纹 5A8C1CE3…3DF399（openssl 实测，与 BEFORE-INSTALL 一致）。安装不自动导入；独立工具 `signing/trust-jarvis-signing.ps1` 显示主体/用途/有效期/指纹，输入 YES 后才导入当前用户 Root+TrustedPublisher，所有权记录、移除只删自己装的、私钥不进包。SmartScreen 仍按未签名提示，属预期 |
| LGPL | lxml 静态链 libiconv：`licenses/LGPL-SOURCE-OFFER.txt`（三处同字节）书面要约 + 材料 `packaging/lgpl-sources/` 11 份逐份 SHA256 与 MANIFEST 一致（本线实测 11/11）。本线补：单跑 build_windows_installer.ps1 也复制材料到 `dist/release-gate/lgpl-sources/` 随交付归档（此前只有 package-frozen.ps1 做） |
| SBOM/NOTICE | 仓内 `docs/compliance/sbom-cyclonedx.json` 221 组件（200 requirements 钉+7 native+14 五家移植），`generate_sbom.py --verify-only` 通过；payload 内 SBOM 由 sbom_audit 按实装现算，NOTICES 由 third_party_notices 按 dist-info 现算，licenses/ 19 项全文随包。本线修 SBOM 测试陈旧计数 196/217→200/221 |
| 单文件工作台 | `ui2-workbench/build-single-file.py` 内联 adapter+rig-engine、剥 PWA 引用；本线干跑产出 954,367 字节，sha256 09cee00f…，零外部 script。本线补：构建脚本同源生成 `dist/installer/JARVIS-2.0-workbench-single-file.html` 并登记 SHA256SUMS |

## 本线修复的打包缺陷
1. **ui2-workbench 不入包（主缺陷）**：payload/升级包/升级器只带旧 console/，
   安装版 /ui2 静默不挂载。已全链补齐：stage_payload 复制（99 文件/4.72MB，
   缺 index/adapter 显性失败）、build_release 探测树、make_release APP_TREE_DIRS+
   必备、升级器 INSTALL_ROOTS+严格剪枝、必备清单 10→12 四处同步
   （diagnostics/Install-Jarvis.ps1/NSI/stage_payload）、ps1 入口检查。
2. ISCC 5 回退与工具链钉死 6 冲突 → 删除回退，缺 6 显性退出 2 不伪造。
3. `-Version` 可与真源脱节出包 → 不一致即拒绝。
4. LGPL 材料单跑主构建脚本不归档 → 复制到 dist/release-gate/lgpl-sources/。
5. 单文件工作台不随构建产出、易与安装版漂移 → 同源生成+SHA256SUMS 登记。
6. 安装文案与零账号冲突：START-HERE 生成文/BEFORE-INSTALL 仍写建管理员/
   登录页、签名者旧名 CN=贾维斯、licenses 计数 18→19 → 全部订正为
   无账号直开控制台、连接/跳过模型、建 Bot 聊天。
7. SBOM 测试计数陈旧（196/217）→ 200/221，与实测一致。

## Linux 干跑证据（本线实测）
- toolchain linux/windows 自检全 OK（python3.12.3/uv0.13.13/makensis3.09/
  osslsigncode2.8/openssl3.0.13/git2.43；powershell/iscc 标 Windows-only）。
- `inject_installer_version.py --check` 通过；SBOM `--verify-only` 通过
  （221=200+7+14；uv.lock 漂移警告见阻塞）。
- LGPL MANIFEST 11/11 哈希+字节一致（git blob 实测）。
- 证书 openssl 解析：主体/颁发者/有效期/指纹如上。
- ui2 拷贝实测：99 文件 4,719,590 字节，index/adapter 在位，构建脚本排除。
- 单文件构建实测：954,367 字节 sha256 09cee00f…，零外部 script。
- NSIS fixture 编译（真实 nsi+真实 ico/ui2+桩必备文件）：makensis 成功，
  exe 747,094 字节 sha256 5b1735f1…（fixture，非真实 payload）。
- 测试：新增 test_packaging_ui2_workbench 6 项 + 必备清单/版本注入/签名策略/
  SBOM 共 25 passed 1 skipped；版本一致性等 49 passed（3 项因稀疏检出缺
  文件未跑：health_api/tray service 导入，非代码失败）。
- 未跑：build_release 全量可重现（稀疏检出缺 src 全树+console 全树，且配额
  紧张全量 worktree 检出失败）；stage_payload 全量组装（需 Windows runtime）。

## 必须 Windows 真机 / Windows runner 才能验（未验，不冒充）
1. ISCC 6 真编译 Inno 安装器 + 安装/覆盖升级/卸载保留数据全流程。
2. payload 组装（离线 CPython+pywin32+tkinter）与 smoke_payload 真启动。
3. 自签名真签（私钥离线保管，DPAPI）+ Get-AuthenticodeSignature 状态 +
   SmartScreen 实际提示 + 证书工具导入/移除真操作。
4. 托盘 5 状态图标真机显示、快捷方式图标、任务栏/开始菜单呈现、DPI 缩放。
5. D 盘/无 D 盘回退、数据目录页、MAX_PATH、中文路径、杀毒隔离恢复提示。
6. 直开控制台→连接/跳过模型→建 Bot→真聊天（需真模型 Key 或 Ollama）。
7. 升级包 apply+回滚、prune 清理、旧版数据保留。

## Hughes 真机验收步骤（最终包到手后，约 15 分钟）
1. 核 SHA256：对照交付 SHA256SUMS.txt 核 exe/升级 zip/单文件三项哈希。
2. 双击 Jarvis-Setup-1.0.0.exe：SmartScreen 提示点「更多信息→仍要运行」
   （自签名预期）；确认安装目录 D:\Jarvis、数据目录 D:\JarvisData（或回退说明）。
3. 装完勾选立即启动：应直开控制台，**无注册/登录墙**，左侧只有 Jarvis 本体。
4. 连接模型：选 DeepSeek 等填 Key 测试连接；或先跳过，确认能进控制台、
   之后在「连接模型」可补。跳过时聊天应诚实提示未连接，不假回复。
5. 新建 Bot：填名字+一句话职责+选吉祥物，确认创建；打开聊天发一句话，
   有真模型时应流式回复；刷新/重启后 Bot 与聊天记录仍在。
6. 看图标：桌面/开始菜单快捷方式、托盘、卸载列表均为蛋形吉祥物，无旧图标；
   关窗口后托盘驻留，托盘菜单可重开控制台/停止/退出。
7. 打开 /ui2 工作台（地址栏把路径改成 /ui2/）：应同源打开 2.0 工作台，
   不是 404/白屏。单文件 HTML 双击应能独立打开（原型/真后端以页面标注为准）。
8. 证书（可选）：开始菜单「测试证书工具（安装信任）」核对指纹
   5A8C…F399 后输入 YES 导入；「移除信任」应只移除它自己装的。
9. 卸载：默认保留数据；重装后 Bot/聊天/Key 配置仍在。

## 阻塞 / 待主线裁定
- **默认入口**：桌面快捷方式开 `/`（旧 console），/ui2 已随包但不是默认入口。
  最终版是否改开 `/ui2/` 需主线/Hughes 裁定，本线未擅自改桌面壳。
- **uv.lock 漂移**：SBOM 校验警告 uv.lock 与 requirements 不一致（70 包仅
  lock 内多为 dev/extra，21 处版本差）。发行锁是 requirements.txt，payload
  按它装；lock 重同步是独立决策，未在本线动。
- **签名私钥**：不在仓库/包内，Windows 构建机需离线私钥（DPAPI）才能真签；
  无私钥时脚本明说未签名，不伪造。
- **配额**：全量 worktree 检出撞 Disk quota，本线稀疏检出施工；全量
  build_release 可重现干跑待配额缓解或 Windows runner。
- 发行号 1.0.0 vs 产品 2.0 口径如上，升号待裁定。
