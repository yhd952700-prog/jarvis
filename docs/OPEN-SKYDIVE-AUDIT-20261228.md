# Open Skydive 审计（Skydive 类队列第 1 个，2026-12-28）

Hughes 2026-12-29 06:41 PST 令「排队审计最像的几个，学能学的进贾维斯」。
对象 Valen-Team/open-skydive，浅克隆临时目录静态审计，未安装、未运行、未操作真实桌面/账号，克隆用完清理、不进公开仓。
版本：v0.6.7（README），克隆 HEAD 1f3a4a6。
许可证：仓库根 LICENSE 原文核实为 Apache License 2.0；根目录无 NOTICE 文件（语音包署名在 docs/licenses/）。本批只学设计模式、未复制其代码，故无 NOTICE 义务产生；将来若借代码须保留 Apache-2.0 署名。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 三堆对照（贾维斯真实执行环境 + 审批门 + 权限中心）

### 已有更强
- 硬底线审批：它付款/删除/发布/授权/终端/敏感输入/多行文本任意档位强制确认，Turbo 仅本次不持久化。贾维斯保留边界（付款/购买/合同/支出/API Key，src/common/reserved_boundary.py 引擎外唯一真相源）+ 敏感第六类（对外发送/发布恒问）+ 桌面 click/type/key 恒走审批 + always-ask kinds（purchase/login_fill/sudo/host/cross-Space）永不自动化 + 禁区目标（终端/安全中心/注册表等）直接拒绝。删除/终端在贾维斯是 Hughes 档位语义（never_ask 覆盖、run_all 仍确认 delete/deploy），与定版冲突不擅自改，登记残留。
- 验证否决：它双脑独立模型复核坐标/风险、不一致拦截。贾维斯 verify-before-click（observation epoch+sha256 新鲜度、expected_element 身份/覆盖复核、画面变化拒绝）是确定性判定，不依赖第二模型猜测；双脑请求数中位数 3→15、样本小（其自测文档如实标注）。
- 隐私马赛克：它排除应用截图黑屏并阻断 AX/OCR/MCP 读取。贾维斯 screen_privacy 文本/区域遮罩 + OCR 隐私口径 + 禁区目标拒绝；按应用排除清单未做，见下。
- MCP 私有 IPC：公开资料称 Unix socket/命名管道无 TCP，实查文档为 loopback 127.0.0.1 随机端口 + 32 字节 Bearer token + bridge.json 私有权限（0700/0600、拒符号链接、关开关即吊销），且同 OS 用户进程可读 token，文档如实披露。贾维斯 localhost 绑定 + 服务端审批同级；其「桥断开绝不静默回落全屏截图、观察范围永不扩大」口径值得记。
- 签名/SHA256：mac Developer ID 公证、Windows 未签名（SignPath 待批）如实标注、SHA256SUMS + 安装脚本先校验。贾维斯正式包门未过、Windows 真机未验，同为残留，不学其未签名分发。
- 离线中英语音：134MB sherpa-onnx 中英流式包内置、SHA256 钉版、可选 Qwen3-ASR/Whisper 按需下载。贾维斯语音面另有路线，包体积/Windows 打包触发条件见下。

### 缺且值得学（本批落地 1 项，其余登记触发）
- **Guide-only / dry-run 预览（已落地）**：它 MCP act 默认 dry-run、只标注不操作。贾维斯 desktop execute 此前无预览路径，每次调用不是真执行就是建审批单。现 service.execute(dry_run=True) 跑完全部边界检查（白名单/租约/参数/禁键/always-ask/观察令牌/暂停）后返回 dry_run 不派发、不建单、不消费批准；假值串 flag 拒绝；网关 DesktopActionRequest.dry_run exact bool 同判。守卫 tests/test_open_skydive_audit_20261228.py 先红 4 后绿 4。
- 虚拟指针预瞄落点（蓝色指针先瞄准再点击）：贾维斯无 overlay 指针。触发：Windows 真机桌面控制验收轮，与工作台电脑区画面同批做，不单独立项。
- 按应用排除清单（截图黑屏 + 阻断读取）：触发：真机截图面接通后，排除清单归 screen_privacy 唯一权威。
- 观察范围永不扩大/桥断开不回落：贾维斯截图面接 MCP/外部代理时写入契约，触发同上。
- 离线语音包钉版 SHA256 + 按需下载：触发：语音输入立项时按其钉版校验口径，包不进仓库。

### 不学
- Turbo 档本身（贾维斯档位定版已覆盖语义）、Skywing 桌面伙伴（吉祥物家族定版）、托管 Valen-Decision 云端复核（截图出境、与本地优先冲突）、curl|sh 一行安装（供应链面）、Electron 整壳（贾维斯形态定版不动）。

## 残留/未验
删除/终端硬底线与 Hughes 档位定版冲突未改，待 Hughes 裁定是否升格；CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号未验。存量坏行未动。
