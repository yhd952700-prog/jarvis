# 媒体：出图与推镜视频（能力阶段，宪章决定 ④ 第四项）

Bot 给提示词就能出图、能出视频。两件工具（`media.*`，B 档默认关）：

| 工具 | 作用 | 引擎 |
| --- | --- | --- |
| `image_generate` | 提示词 -> 一张图 | Pollinations（云端免费免 Key）；离线 fallback 为 PIL 程序化渲染 |
| `video_generate` | 提示词/图片 -> 一段推镜视频 | 本机 ffmpeg Ken Burns |

## 出图

- 默认 `engine="auto"`：先调 Pollinations（`image.pollinations.ai`，Flux 系，
  本机实测 200 / 约 36KB / 约 1.2 秒）；失败则 fallback 到 procedural，
  结果里标 `fallback_from="pollinations"` 与原因，不静默换引擎。
- 显式 `engine="pollinations"` 失败即报错；`engine="procedural"` 走本机
  PIL 渲染（提示词哈希定调色 + 渐变天空 + 远山 + 文字条，确定性出图）。
- **procedural 不是扩散模型**：结果 `engine` 诚实标 `procedural`，绝不
  冒充 AI 图。
- 尺寸限 256–1024（默认 1024×1024）；出图只写数据目录 `media/images/`，
  显式 `out_path` 须在数据目录内。
- 提示词会发往 Pollinations（第三方）：工具默认关闭，用户在设置里打开
  才用。

## 视频

- `video_generate` 是**图片推镜**（Ken Burns：静态图 + 缓慢推镜 → mp4，
  H.264），不是逐帧生成的文生视频；成片经 ffprobe 验时长/编码才算数。
- 给 `image_path` 用那张图；只给 `prompt` 先出图（auto 引擎）再推镜；
  时长 1–30 秒（默认 5 秒）。出片只写数据目录 `media/videos/`。

## 文生视频（云端）：未提供

云端逐帧文生视频（Runway / Luma）**未提供**：本项曾经只有接口位置 +
价目表（`generate_video_cloud`，有 Key 也照样报错、不调用），Phase 4
stubs 线已将其删除——不留“配个 Key 就能用”的壳。当前能出视频的唯一
路是本机 ffmpeg Ken Burns 图片转视频（见上节）。要真文生视频，等主线
另行立项：接通真实服务 + 显式成本上限（每调用预估成本 + 日/月上限 +
超限显性拒绝）后才算提供，在此之前不要在任何界面、文档或工具描述里
暗示它能用。

## 局限（诚实写）

- 本机 1.5 核 / 约 3.4GB 可用内存，跑不动本地扩散模型（torch 未装、
  SD 需数 GB 内存与十余分钟 CPU 推理），故出图走云端免费路 + 本机
  程序化 fallback，不硬上本地大模型。
- Pollinations 是匿名免费服务：有速率限制，画风与质量随服务端模型走；
  离线时只出 procedural 图。
- 推镜视频无配乐、无口播、无逐帧运动；要真文生视频等云端接入。
- 出图/出视频的提示词与文件只落本机数据目录，不进代码仓。

## 测试

`tests/test_media_tools.py`：程序化渲染确定性、出图 fallback、显式
out_path 越界拒绝、Pollinations 实测（不可达则 skip）、ffmpeg 推镜
成片验时长、注册表只含三条真实引擎（无云端文生视频行）、工具注册与分档。
