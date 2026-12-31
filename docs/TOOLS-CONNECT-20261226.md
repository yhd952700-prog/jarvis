# 技能/工具开源补上（2026-12-26，Hughes 批准）

## 本批已接
- Tesseract OCR（Apache-2.0）：`ocr_tesseract` 外部进程工具，默认关；
  未装如实 unavailable。OCR 首选 RapidOCR 不变，Tesseract 第二引擎。
- FFmpeg（LGPL 构建）：`media_convert_ffmpeg` 外部进程格式转换，
  默认关，只写数据目录；不打包二进制，GPL 构建不随包分发，NOTICE 已登记。
- MCP 单件抽：官方 git server preset（MIT，uvx mcp-server-git）入
  presets 清单（6→7），走既有 store/审批门，不整仓搬。

## 不接/待批
- Pandoc（GPL）：单独批，未接。
- yt-dlp：Hughes 2026-12-26 18:43 PST 定更宽规矩后已接（见下）。

## 扩审计候选（Hughes 18:40 PST 问其他工具）
| 候选 | 许可证 | 建议 |
|---|---|---|
| SearXNG 搜索 | AGPL-3.0 | 单独批；自建实例外部服务调用可谈，不嵌代码 |
| OpenStreetMap/Leaflet | ODbL 数据/MIT 地图库 | 可接：瓦片须守 OSM 使用政策或自建瓦片；前端地图须走既有地图口径 |
| Piper 语音合成 | MIT（声音模型逐个核） | 可接外部进程，模型按需下载不进仓 |
| LibreTranslate | AGPL-3.0 | 单独批；外部服务调用或换 Argos Translate（MIT）优先 |
| ECharts 图表 | Apache-2.0 | 可接前端单件，形状不动、单 UI 负责人批 |
| Blender | GPL | 外部进程单独批，不嵌 |
| FreeCAD | LGPL-2.1+ | 外部进程可接，体积大按需装 |
| CalDAV（radicale 等） | GPL（radicale）/客户端库多 MIT | 客户端接 CalDAV 协议可，服务端单独批 |
| 数据库工具（sqlite/duckdb） | 公有领域/MIT | 已有 duckdb 登记；sqlite 工具面可扩 |

## 技能审计登记（Hughes 18:41 PST 问技能开源补上）
- Anthropic 官方技能集：逐件核许可证（部分无许可证不抽），只抽单件、
  安全扫描（SkillSpector）过后入技能库，不整仓搬。
- ECC / agent-skills：同口径，抽单件、去脚本钩子遥测、留 NOTICE。
- 社区技能：来源不明不抽；每件许可证+扫描+人工看三门齐才入。
- 既有登记见 oss-registry 与技能库管理面，本批不新增技能文件。

## yt-dlp 已接（Hughes 更宽规矩，2026-12-26 18:43 PST）
- `media_download_ytdlp` 外部进程工具（Unlicense 本体，不打包二进制），
  Hughes 让下的就下、不拦内容；工具页可见可开关（B 档默认关）。
- 工具边界：只收 http/https 链接、参数列表传参防注入、只写数据目录
  downloads/、单条不下播放列表；每次下载（成功/失败/未装）记录落
  downloads/download-log.jsonl，Hughes 随时可查。
- 本机未装 yt-dlp 时如实 unavailable，不假装下载成功。


## tools-connect-b 已接（2026-12-26 待接排批，许可证干净）
- 地图 `map_osm_search`：OpenStreetMap Nominatim 地点搜索，数据
  ODbL、结果带署名与地图链接；不抓瓦片，守 OSM 使用政策。
- Piper `tts_piper`：MIT 外部进程第二语音引擎，声音模型放数据
  目录 piper/ 逐个核许可证按需装不进仓；首选 voice_speak 不变。
- ECharts `chart_echarts_spec`：Apache-2.0 只出 option 规格 JSON，
  前端本地渲染不引 CDN；用量岛 uPlot 不变。UI 渲染归单 UI 批。
- CalDAV `caldav_calendar_sync`：委托既有 sync_caldav 唯一权威，
  caldav 双许可按 Apache-2.0；密码只用本次连接不存储不回显，
  只收 https（本机除外）。
- Argos `translate_argos`：MIT 离线翻译可选档，未装库/语言包
  如实 unavailable、不自动下载；模型网关翻译权威不变。
- 五件均 B 档默认关，工具页目录/开关/分档同轮登记。
- 如实未验：本机未装 piper/argos/caldav，真合成/真翻译/真同步
  待装后验；地图真查依赖网络，守卫只测形状与解析清洗。

## tools-ax 已接（Hughes 2026-12-27 补工具并真试能不能用）
- 图片 `image_pillow_process`：Pillow（HPND）缩放/转格式/压缩，
  只写数据目录 images/。真试：64x32 PNG -> 16x8 JPG 成功。
- 音视频 `media_probe_ffprobe`：ffprobe 外部进程（LGPL 构建）。
  真试：ffmpeg 生成 1 秒正弦 wav，探针读出 audio 流与时长。
- 文档 `document_docx_text`：python-docx（MIT）只读。
  真试：生成 docx 读回中文段落。
- 表格 `data_openpyxl_read`：openpyxl（MIT）只读。
  真试：生成 xlsx 读回 sheet 与行。
- 数据 `data_sqlite_readonly`：SQLite（公有领域）只收单句
  SELECT、连接 mode=ro。真试：建库查询成功，DELETE/多句拒绝。
- 备份 `backup_zip_create`：标准库 zipfile 打包进数据目录
  backups/，只打包不删源、恢复不在本工具。真试：打包读回。
- 网络 `network_http_probe`：标准库 HEAD 探活不下载正文。
  真试：本机 HTTP 服务 200。
- 通知 `notify_desktop`：libnotify notify-send 外部进程（LGPL）。
  本机未装，如实 unavailable，待装后真试（待账号/待装档）。
- 语音已有 voice_speak/voice_transcribe/tts_piper，不重复补。
- 八件均 B 档默认关，工具页目录/开关/分档同轮登记（34->42）。
