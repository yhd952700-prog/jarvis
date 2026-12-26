# 语音（本机语音能力，能力阶段）

> 宪章决定 ④ 第三项。唯一真相源：代码在 `src/ai/tools/voice_tools.py`
> （两件工具函数）、`src/voice/stt.py`（转写）、`src/voice/tts.py`
> （合成）、`src/voice/providers.py`（local/openai 可插拔）、
> `src/gateway/voice.py`（HTTP 端点）、`src/ai/tools/plugin_tools.py`
> （插件工具表与 `build_plugin_tools`）、
> `src/gateway/chat_tool_settings.py`（分档表 `CHAT_TOOL_GRADES`）。
> 本文档只转述代码，不另造口径；冲突时以代码为准。

## 一句话

Bot 的耳朵和嘴都在本机跑：音频文件 -> 文字（faster-whisper 离线识别）、
文字 -> wav 文件（kokoro-onnx 合成）；引擎或模型缺失时诚实报错，不编
结果、不静默出声。

## 两件工具

| 工具 | 干什么 | 分档 | 审批 |
| --- | --- | --- | --- |
| `voice_transcribe` | 音频文件 -> 文字（`audio_path` 须是本机已存在的文件，`language` 默认 `zh`） | B，默认关 | 无 |
| `voice_speak` | 文字 -> wav 文件（默认写数据目录 `voice/out/`；显式 `out_path` 须在数据目录内） | B，默认关 | 无 |

分档登记在 `CHAT_TOOL_GRADES`（`jarvis.voice.*`，两个全在）；工具登记
在 `PLUGIN_TOOL_CATALOG` 与 `build_plugin_tools()`；缺任一处，能力审计
会报 missing_grades / 工具集缺口。

## 引擎与模型（都不在代码仓里）

- 转写（STT）：faster-whisper，CPU + int8。默认模型 `small`（中文够用，
  约 466MB），环境变量 `JARVIS_STT_MODEL` 可改 `tiny` / `base` /
  `small` / `medium` / `large-v3`；首次转写自动从 Hugging Face 下到
  `<数据目录>/voice/models/`，之后完全离线。VAD 过滤 + 不以前文为条件
  （防静音幻觉）。faster-whisper 不可用时退到 whisper.cpp（须本机装好
  `whisper-cli` 且 `JARVIS_WHISPER_CPP_MODEL` 指向 `.bin` 模型）。
  转写前会删掉 `NO_PROXY` 里带方括号的 IPv6 条目（沙箱环境才有，Python
  代理解析会把它误读成 host:port 而报 `Invalid port`，见 `stt.py`）。
- 合成（TTS）：kokoro-onnx（轻量，不拉 torch；torch 版 kokoro 作后路）。
  模型文件需手动下到 `<数据目录>/voice/kokoro/`（来源：kokoro-onnx
  模型文件发布页 `thewh1teagle/kokoro-onnx` releases `model-files-v1.1`）：
  `kokoro-v1.1-zh.onnx`（约 310MB）+ `voices-v1.1-zh.bin`（约 51MB）。
  中文发音走 `misaki[zh]`；默认声音 `zf_001`（女声）。
- 依赖（`pyproject.toml` 语音段）：`faster-whisper>=1.2.1,<2.0`、
  `kokoro-onnx>=0.4.0`、`misaki[zh]>=0.9.0`。`av>=18.1,<19`（PyAV；options 须 >=18.1、
  faster-whisper metadata_errors 须 <19）
  是运行期依赖：录音解码/下混/重采样唯一权威
  （`src/voice/audio_decode.py`，wav/mp3/m4a/webm/ogg/flac 统一
  解成 16k 单声道，不依赖本机 ffmpeg 二进制；av 19 与
  faster-whisper 1.2.1 不兼容故钉 18.1.x，见 `stt.py` 的 wav 兜底）。
- 状态查询：`GET /v1/voice/status`（需登录）返回 STT/TTS 各自的
  `available` / `engine` / 模型位置，不触发下载。

## 局限（诚实边界）

- 合成目前只读中文：onnx 合成固定走 misaki 中文音素（`lang="cmn"`），
  英文文字不要直接喂——英文合成请走云端 provider（见下）。
- 中文合成需要 `misaki[zh]`；`espeak-ng`（GPL-3.0）不随安装包分发，
  用户自行安装——缺失时中文合成明确报错，不静默出声。
- 转写多语言：`language` 参数直通 faster-whisper（`zh` / `en` 等），
  中英文同一条代码路。
- 无麦克风、无扬声器：工具只进出音频文件；录音与播放由前端/用户设备
  负责。单条录音上限 25MB（网关限读 cap+1，超限 413，不全量入内存），单次合成上限 2000 字。
- 唤醒词“贾维斯”（`src/voice/wake.py`，sherpa-onnx KWS）与声纹
  （`src/voice/voiceprint.py`）是另一套能力，不在本阶段范围。
- 云端 provider（OpenAI 兼容的 `/audio/transcriptions` 与
  `/audio/speech`）已留位置：显式配置 `JARVIS_VOICE_OPENAI_BASE_URL` +
  `JARVIS_VOICE_OPENAI_KEY` 才启用，Key 只从环境变量读、绝不进日志。
- **云端 TTS 成本上限（英文合成的接通条件）**：云端合成按字符计价，
  价目以 OpenAI 官方定价页为准（2026-12-08 实查：`tts-1` $15 / 100 万
  字符、`tts-1-hd` $30 / 100 万字符；未知模型按最高已知字符价保守估算）。
  每次调用前先算预估成本并报在结果里（`estimated_cost_usd`，网关走
  `X-Estimated-Cost-USD` 响应头、Bot 工具走返回字段、状态走
  `GET /v1/voice/status` 的 `tts.cost`）；当日 / 当月已花 + 本次预估超
  上限即显性拒绝（网关 429、工具 `budget_exceeded`），调用前拦住、
  不发请求、不花钱。默认上限极低：**日 $1 / 月 $5**（环境变量
  `JARVIS_VOICE_TTS_DAILY_CAP_USD` / `JARVIS_VOICE_TTS_MONTHLY_CAP_USD`
  可调，非法值回落到默认值，绝不因配错而放开）。成功调用的预估成本
  记进台账 `<数据目录>/voice/cloud_tts_spend.json`（UTC 日/月汇总）。
  注意：OpenAI 废弃页把 tts-1 系标为 2027-01-06 停用，换模型时须重核
  价目再改 `src/voice/providers.py` 的价目表。

## 烟测

`tests/test_voice_tools.py`：注册/分档、诚实失败（缺文件/不支持的后缀/
空文字/出目录写）、中文闭环（TTS 合成 -> wav -> STT 转写，文字对得上）。

`tests/test_voice_tts_cost_cap.py`（云端 TTS 成本上限）：价目估算
（tts-1 / tts-1-hd / 未知模型保守价）、日/月上限拒绝（拒绝前不发请求）、
成功记账与状态上报、网关 429 与响应头成本字段、Bot 工具 `budget_exceeded`。
