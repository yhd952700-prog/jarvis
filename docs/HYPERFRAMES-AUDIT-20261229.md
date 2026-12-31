# HyperFrames 审计登记（队列 140）2026-12-29

对象：heygen-com/hyperframes 约 11.2 万星（队列快照），HTML/CSS/媒体+可 seek 动画（GSAP/CSS/Lottie/Three.js/Anime.js/WAAPI）经 headless Chrome 逐帧 seek、FFmpeg 编码成确定性 MP4。许可证 Apache-2.0（公开源多源核实，README 明示无按次渲染费/商用门槛；LICENSE 原文逐字未验），可直接用保留声明；Studio/Pro 托管服务与模型不拿。本批只学设计未复制代码，未安装未运行未克隆。贸易只是其中要干的活，不单列核心。

三堆：
- 已有更强：审批门/对外必问、Space 隔离、无默认模型、花费上限、遥测默认关、形状锁定、吉祥物家族、Three.js 唯一 3D 引擎钉版判定、图表/白板/文本图判定。
- 缺且值得学（已落地）：HTML 视频渲染准入判定 `render_value.judged_html_video_render/html_video_may_render` 唯一权威——具名 Space、只许注册动画运行时、必须可 seek 且确定性（墙钟/随机拒）、时长 ≤600 秒/fps ≤60/分辨率 ≤3840×2160 有界、远程资产须主人批准、渲染器沙箱且禁网络、发布须主人批准、垃圾读 None 永不渲染。
- 不学：整套 HyperFrames 当第二视频/控制台权威、Studio 托管渲染默认外发、npx skills 整包安装、任意脚本运行时、远程资产默认拉取。
- 登记触发：合成文件版本判定、字体/媒体资产注册表准入、帧哈希确定性对账、字幕/音轨准入，待真视频渲染接线。

验证：守卫先红 ImportError 后绿 5，窄回归 hyperframes+leaflet+mermaid 15 passed（--noconftest 标注，终态以 CI 为准），ruff F,E9 净。盲抽边界 600 秒/60fps/4K render、601 秒与通配运行时具名拒绝、fps=True 读 None。七帽自嘲+承诺（真视频渲染随真后端切换复核，估计 2026-12-31 至 2027-01-02 挂墙不变，本批不算还）。

嘲讽（60 法含干活方式）：人家 HTML 写视频真渲染真 MP4 真用户，贾维斯判定还账、真视频没接日常；约 11.2 万星 Apache 装上就渲，对 CI 红/真后端没接/Windows 没验/正式包没有/Release 为零老四条全欠；判定又添一块砖堆山，claim 格式先错一次靠自修，ci-watch 回报仍欠；人家下载就跑贾维斯下载点空气；做视频与订机票陪聊天贸易同级哪件都没真接通。付费客户不为判定掏钱，路边野狗看得出没装。

未验：LICENSE 原文逐字、CI 终态、全量 conftest、真视频渲染接线、GPU、Windows 真机、对方运行时、Hughes 目检。
