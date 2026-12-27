"""聊天可调用的插件安全子集（0.4.6 C 组，5-4 一期）。

只接 ``plugins/`` 里**纯计算、无外部依赖、无写文件**的子集，直接委托给
插件类本身（不是把逻辑重写一份），每件都标明来源插件与权限：

================  ====================  ================================
聊天工具           来源插件             权限
================  ====================  ================================
``calculate``      builtin.CalculatorTool  纯计算（AST 求值，无 eval）
``base64_text``    plugins/base64       纯计算（只编解码文本）
``hash_text``      plugins/hash         纯计算（只算文本摘要）
``convert_units``  plugins/units        纯计算（查表换算）
``timezone_time``  plugins/timezone     纯计算（时区换算/报时）
``generate_uuid``  plugins/uuid         纯计算（生成 UUID，不碰网络/文件）
``roman_numeral``  plugins/roman_numeral 纯计算（阿拉伯数字 ↔ 罗马数字）
``make_slug``      plugins/slug         纯计算（标题转 URL slug）
``knowledge_search`` builtin.KnowledgeSearchTool 读本地知识库向量索引
``web_search``     builtin.WebResearchTool 读公开联网检索源
``browser_navigate`` browser_tools.BrowserSession 打开 URL（只读浏览）
``browser_read``    browser_tools.BrowserSession 读当前页正文与链接（只读）
``browser_click``    browser_tools.BrowserSession 点元素（只导航/改页内状态）
``browser_fill``     browser_tools.BrowserSession 给输入框填值（不提交）
``browser_submit``   browser_tools.BrowserSession 提交表单（须审批单 approved）
================  ====================  ================================

刻意**没接**的（审过，留档）：

* ``x_search_recent`` / ``x_user_timeline``（X 实时）：须走 X 官方 API
  （pay-per-use，无免费层），开户/充值待 Hughes 裁定；Phase 4 stubs 线
  已撤注册，工具层回 ``not_available``（见 ``x_tools.py``），待裁定后
  由另线接线（注册 + 成本上限）再启用。

* ``qrcode`` 已于 2026-12-27 接线（tools-install-clear）：qrcode 库
  BSD-3 声明进 tools-oss extra，真出图写数据目录，无库诚实
  unavailable，绝不回退插件的假图案。
* ``calendar`` / ``todo`` / ``notes`` 等：带状态、要读写文件，本轮不接。
* 碰文件/网络/跑命令的插件（``web_scraper``、``weather``、``translate``、
  ``rss``、``currency`` 等）：下一轮走低完整性进程 + 审批 + 审计再接。

开关：这些工具由 ``make_tools()`` 注册进聊天提示词；网关
``POST /v1/skills/{id}/run`` 是另一条线——那是人手动跑“已安装技能包”
的执行面，见 ``docs/skills-knowledge-memory.md`` 的分工说明。
"""

from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Dict, List

from ..tool_registry import Tool
from .browser_tools import (
    browser_click,
    browser_evidence,
    browser_fill,
    browser_navigate,
    browser_read,
    browser_select,
    browser_submit,
    browser_tabs,
    browser_wait,
)
from .media_tools import image_generate, video_generate
from .oss_tools import (
    backup_zip_create, caldav_calendar_sync, chart_echarts_spec,
    data_openpyxl_read, data_sqlite_readonly, document_docx_text,
    image_pillow_process, map_osm_search, media_convert_ffmpeg,
    media_download_ytdlp, media_probe_ffprobe, network_http_probe,
    notify_desktop, ocr_tesseract, qrcode_generate,
    translate_argos, tts_piper)
from .voice_tools import voice_speak, voice_transcribe
from .deep_research_tools import deep_research
from src.common.data_paths import legacy_plugins_dir

#: 工具 id → 来源插件（前端技能页与文档共用同一张表）。
PLUGIN_TOOL_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "jarvis.plugin.calculate",
        "name": "calculate",
        "source": "src/ai/tools/builtin.py:CalculatorTool",
        "description": "安全求值数学表达式（AST 求值，无 eval）",
        "permission": "纯计算，无网络、无写文件",
        "available": True,
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.plugin.base64",
        "name": "base64_text",
        "source": "plugins/base64:Base64Plugin",
        "description": "Base64 / Base64URL 编解码文本",
        "permission": "纯计算，无网络、无写文件",
        "available": True,
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.plugin.hash",
        "name": "hash_text",
        "source": "plugins/hash:HashPlugin",
        "description": "算文本的 MD5 / SHA-1 / SHA-256 / SHA-512 摘要",
        "permission": "纯计算，无网络、无写文件",
        "available": True,
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.plugin.units",
        "name": "convert_units",
        "source": "plugins/units:UnitsPlugin",
        "description": "单位换算（长度/重量/温度/体积/面积/速度/时间/数据量）",
        "permission": "纯计算，无网络、无写文件",
        "available": True,
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.plugin.timezone",
        "name": "timezone_time",
        "source": "plugins/timezone:TimezonePlugin",
        "description": "时区换算、报时（convert / now）",
        "permission": "纯计算，无网络、无写文件",
        "available": True,
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.plugin.uuid",
        "name": "generate_uuid",
        "source": "plugins/uuid:UuidPlugin",
        "description": "生成 UUID（v1/v3/v4/v5/v7，默认 v4）",
        "permission": "纯计算，无网络、无写文件",
        "available": True,
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.plugin.roman_numeral",
        "name": "roman_numeral",
        "source": "plugins/roman_numeral:RomanNumeralPlugin",
        "description": "阿拉伯数字 ↔ 罗马数字（1–3999）",
        "permission": "纯计算，无网络、无写文件",
        "available": True,
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.plugin.slug",
        "name": "make_slug",
        "source": "plugins/slug:SlugPlugin",
        "description": "标题转 URL slug（去停用词、可限长度）",
        "permission": "纯计算，无网络、无写文件",
        "available": True,
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.plugin.qrcode",
        "name": "qrcode",
        "source": "src/ai/tools/oss_tools.py:qrcode_generate",
        "description": "生成真二维码 PNG（qrcode 库 BSD-3，写数据目录）",
        "permission": "纯计算出图，写数据目录 qrcode/；默认关闭",
        "available": True,
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.knowledge.search",
        "name": "knowledge_search",
        "source": "src/ai/tools/builtin.py:KnowledgeSearchTool",
        "description": "搜本地知识库（向量检索）；没配 embedding 时诚实报错",
        "permission": "只读本地知识库，无网络、无写文件",
        "available": True,
        "grade": "B",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
    },
    {
        "id": "jarvis.knowledge.ingest",
        "name": "knowledge_ingest",
        "source": "src/ai/tools/builtin.py:KnowledgeIngestTool",
        "description": "把一段文字存进本地知识库（分块+向量化+入库）；没配 embedding 时诚实报错",
        "permission": "写本地知识库，无网络",
        "available": True,
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
    },
    {
        "id": "jarvis.web.search",
        "name": "web_search",
        "source": "src/ai/tools/builtin.py:WebResearchTool",
        "description": "联网查东西（Hacker News / GitHub / arXiv，带来源与时间）",
        "permission": "只读公开检索源；默认开启，可在设置里关闭",
        "available": True,
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "builtin",
    },
    {
        "id": "jarvis.browser.navigate",
        "name": "browser_navigate",
        "source": "src/ai/tools/browser_tools.py:browser_navigate",
        "description": "用真浏览器打开一个 http/https 链接，返回标题与状态",
        "permission": "只读浏览，不提交表单；默认开启，可在设置里关闭",
        "available": True,
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.browser.read",
        "name": "browser_read",
        "source": "src/ai/tools/browser_tools.py:browser_read",
        "description": "读当前页正文与链接（未打开页面时诚实报错）",
        "permission": "只读浏览，不提交表单；默认开启，可在设置里关闭",
        "available": True,
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.browser.click",
        "name": "browser_click",
        "source": "src/ai/tools/browser_tools.py:browser_click",
        "description": "点一个元素（链接/按钮）；撞上提交控件只回 approval_required，绝不点下去",
        "permission": "只导航或改页内状态，不提交表单；默认开启，可在设置里关闭",
        "available": True,
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.browser.fill",
        "name": "browser_fill",
        "source": "src/ai/tools/browser_tools.py:browser_fill",
        "description": "给输入框填值（只改会话内状态，不提交）",
        "permission": "只改会话内状态，不提交表单；默认开启，可在设置里关闭",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.browser.submit",
        "name": "browser_submit",
        "source": "src/ai/tools/browser_tools.py:browser_submit",
        "description": "提交表单：approval_id 须在工作流 store 里 approved 且未过期，否则拒绝、不动手",
        "permission": "提交表单（对外动作）：每次提交须审批单 approved；默认关闭，开关要正式确认",
        "available": True,
        "grade": "C",
        "permissions": ["exec"],
        "confirm": "formal",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.browser.wait",
        "name": "browser_wait",
        "source": "src/ai/tools/browser_tools.py:browser_wait",
        "description": "等元素或文本出现/消失（Playwright 原生等待策略）",
        "permission": "只读等待，不提交表单；默认开启，可在设置里关闭",
        "available": True,
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.browser.tabs",
        "name": "browser_tabs",
        "source": "src/ai/tools/browser_tools.py:browser_tabs",
        "description": "多标签列/切/关，并看本会话下载记录",
        "permission": "只改会话内状态，不提交表单；默认开启，可在设置里关闭",
        "available": True,
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.browser.select",
        "name": "browser_select",
        "source": "src/ai/tools/browser_tools.py:browser_select",
        "description": "下拉框选值（按选项值或标签）",
        "permission": "只改会话内状态，不提交表单；默认开启，可在设置里关闭",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.browser.evidence",
        "name": "browser_evidence",
        "source": "src/ai/tools/browser_tools.py:browser_evidence",
        "description": "browser evidence 证据包：动作流水/下载/标签（填入值永不入包）",
        "permission": "只读本会话证据，不提交表单；默认开启，可在设置里关闭",
        "available": True,
        "grade": "B",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.voice.transcribe",
        "name": "voice_transcribe",
        "source": "src/ai/tools/voice_tools.py:voice_transcribe",
        "description": "音频文件 -> 文字（本机 faster-whisper，离线；引擎缺失诚实报错）",
        "permission": "只读本机音频文件，不上云、不录音；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.voice.speak",
        "name": "voice_speak",
        "source": "src/ai/tools/voice_tools.py:voice_speak",
        "description": "文字 -> wav 文件（默认本机 kokoro-onnx；云端启用时走云端合成、带成本上限；引擎缺失诚实报错）",
        "permission": "只写数据目录 voice/out/ 下的 wav，不对外发声；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.research.deep",
        "name": "deep_research",
        "source": "src/ai/tools/deep_research_tools.py:deep_research",
        "description": "多轮研究：拆子问题 → 多轮搜 + 深读来源 → 带来源引用的报告（只读；X 实时未提供，不含 X 腿）",
        "permission": "只读公开检索源 + 深读来源页；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.media.image",
        "name": "image_generate",
        "source": "src/ai/tools/media_tools.py:image_generate",
        "description": "提示词 -> 一张图（Pollinations 免费免 Key；离线 fallback 为 PIL 程序化渲染，元数据诚实标注）",
        "permission": "提示词发往 Pollinations（第三方）；出图只写数据目录 media/images/；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.media.video",
        "name": "video_generate",
        "source": "src/ai/tools/media_tools.py:video_generate",
        "description": "提示词/图片 -> 一段推镜视频（本机 ffmpeg Ken Burns；不是逐帧文生视频）",
        "permission": "只写数据目录 media/videos/；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.ocr",
        "name": "ocr_tesseract",
        "source": "src/ai/tools/oss_tools.py:ocr_tesseract",
        "description": "图片 -> 文字（本机 Tesseract 外部进程 Apache-2.0；未装如实报，首选 RapidOCR 不变）",
        "permission": "只读本机图片；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.convert",
        "name": "media_convert_ffmpeg",
        "source": "src/ai/tools/oss_tools.py:media_convert_ffmpeg",
        "description": "音视频/图片格式转换（本机 FFmpeg 外部进程 LGPL 构建；只写数据目录）",
        "permission": "只写数据目录；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.download",
        "name": "media_download_ytdlp",
        "source": "src/ai/tools/oss_tools.py:media_download_ytdlp",
        "description": "下载音视频（本机 yt-dlp 外部进程 Unlicense；Hughes 让下的就下，记录可查）",
        "permission": "只写数据目录 downloads/；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec", "network"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.map",
        "name": "map_osm_search",
        "source": "src/ai/tools/oss_tools.py:map_osm_search",
        "description": "地点搜索（OpenStreetMap 数据 ODbL 署名；连不上如实报）",
        "permission": "联网查地点；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.tts_piper",
        "name": "tts_piper",
        "source": "src/ai/tools/oss_tools.py:tts_piper",
        "description": "文字转语音（本机 Piper 外部进程 GPL-3.0 不进包，第二引擎；未装如实报）",
        "permission": "只写数据目录 voice/out/；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.chart",
        "name": "chart_echarts_spec",
        "source": "src/ai/tools/oss_tools.py:chart_echarts_spec",
        "description": "数据转 ECharts 图表规格（Apache-2.0，前端本地渲染不引 CDN）",
        "permission": "只算规格不写文件；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": [],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.caldav",
        "name": "caldav_calendar_sync",
        "source": "src/ai/tools/oss_tools.py:caldav_calendar_sync",
        "description": "CalDAV 外部日历同步进本机库（caldav 按 Apache-2.0；密码不存储）",
        "permission": "联网同步日历写本机库；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.translate_argos",
        "name": "translate_argos",
        "source": "src/ai/tools/oss_tools.py:translate_argos",
        "description": "离线翻译（Argos Translate MIT；未装库/语言包如实报不自动下载）",
        "permission": "本机离线翻译；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.image_pillow",
        "name": "image_pillow_process",
        "source": "src/ai/tools/oss_tools.py:image_pillow_process",
        "description": "图片缩放/转格式/压缩（Pillow HPND；只写数据目录）",
        "permission": "只写数据目录 images/；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.probe",
        "name": "media_probe_ffprobe",
        "source": "src/ai/tools/oss_tools.py:media_probe_ffprobe",
        "description": "音视频信息探针（本机 ffprobe 外部进程 LGPL 构建）",
        "permission": "只读本机文件；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.docx",
        "name": "document_docx_text",
        "source": "src/ai/tools/oss_tools.py:document_docx_text",
        "description": "Word 文档读文字（python-docx MIT；只读）",
        "permission": "只读本机文档；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.xlsx",
        "name": "data_openpyxl_read",
        "source": "src/ai/tools/oss_tools.py:data_openpyxl_read",
        "description": "Excel 表格读行数据（openpyxl MIT；只读）",
        "permission": "只读本机表格；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.sqlite",
        "name": "data_sqlite_readonly",
        "source": "src/ai/tools/oss_tools.py:data_sqlite_readonly",
        "description": "SQLite 只读查询（公有领域；只收 SELECT）",
        "permission": "只读本机数据库；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.backup_zip",
        "name": "backup_zip_create",
        "source": "src/ai/tools/oss_tools.py:backup_zip_create",
        "description": "文件夹打包 zip 备份（标准库 zipfile；只写数据目录）",
        "permission": "只写数据目录 backups/；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.http_probe",
        "name": "network_http_probe",
        "source": "src/ai/tools/oss_tools.py:network_http_probe",
        "description": "网址探活（标准库；只探状态不下载正文）",
        "permission": "联网探活；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
    },
    {
        "id": "jarvis.tools.notify",
        "name": "notify_desktop",
        "source": "src/ai/tools/oss_tools.py:notify_desktop",
        "description": "桌面通知（libnotify notify-send 外部进程 LGPL；未装如实报）",
        "permission": "本机桌面通知；默认关闭，需用户在设置里打开",
        "available": True,
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
    },
]

_PLUGIN_SINGLETONS: Dict[str, Any] = {}

#: 顶层 ``plugins/`` 包在仓库根下。不能直接 ``import plugins``：``src/``
#: 也在 sys.path 上，``src/plugins``（沙箱后端）会先占住 ``plugins`` 这个
#: 顶层名，且一旦被别的模块 import 过就缓存在 ``sys.modules`` 里换不掉。
#: 因此按文件位置把仓库根下的 ``plugins/`` 以别名
#: ``jarvis_chat_plugins`` 单独挂成一个包再导入——插件模块里的相对导入
#: （``from ..plugin_base import ...``）按 ``__package__`` 解析，别名下
#: 一样能找到 ``plugin_base``，与 ``src.plugins`` 互不干扰。
#: 顶层目录位置唯一收敛到 ``src.common.data_paths.legacy_plugins_dir``。
_ALIAS_PKG = "jarvis_chat_plugins"


def _ensure_alias_package() -> None:
    import importlib.util
    import sys

    if _ALIAS_PKG in sys.modules:
        return
    plugins_dir = str(legacy_plugins_dir())
    spec = importlib.util.spec_from_file_location(
        _ALIAS_PKG,
        str(Path(plugins_dir) / "__init__.py"),
        submodule_search_locations=[plugins_dir],
    )
    if spec is None or spec.loader is None:  # pragma: no cover - 防御性分支
        raise ImportError("cannot load plugins package from " + plugins_dir)
    module = importlib.util.module_from_spec(spec)
    sys.modules[_ALIAS_PKG] = module
    spec.loader.exec_module(module)


def _plugin(name: str, cls_path: str):
    """懒加载并激活一个插件实例（失败时抛错，不静默降级）。

    ``cls_path`` 形如 ``"base64.base64_plugin.Base64Plugin"``，即
    ``plugins/<name>/<name>_plugin.py`` 里的类；实际按别名包导入。
    """
    if name not in _PLUGIN_SINGLETONS:
        import importlib

        _ensure_alias_package()
        module_name, class_name = cls_path.rsplit(".", 1)
        module = importlib.import_module(f"{_ALIAS_PKG}.{module_name}")
        plugin = getattr(module, class_name)()
        plugin.initialize()
        plugin.activate()
        _PLUGIN_SINGLETONS[name] = plugin
    return _PLUGIN_SINGLETONS[name]


def _jsonable(value: Any) -> Any:
    """插件返回的 dataclass 转 dict；bytes 字段去掉（摘要已另有 hex 字段）。"""
    if is_dataclass(value):
        data = asdict(value)
        return {k: v for k, v in data.items() if not isinstance(v, (bytes, bytearray))}
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    return value


def _dump(value: Any) -> str:
    return json.dumps(_jsonable(value), ensure_ascii=False, default=str)


# --- dual200 A: builtin-wrapper judgement sole authority is
# the TS core sidecar/src/builtin-wrapper-judgement.ts (IPC
# builtin.wrapper, global_legacy envelope). The four wrappers
# below (calculate / knowledge_search / knowledge_ingest /
# web_search) are thin adapters: builtin import first (old
# order), then staged probes in the old order (a failing gate
# never probes later operands) extracting typed facts only
# (probe booleans, numeric decimal strings, probe error
# source); expression/query/text/title strings never cross
# IPC and message text is refilled locally from the verdict.
# Builtin execution and _dump stay Python data plane. Core
# unavailable raises (fail-closed); no verdict is fabricated
# locally.
_BW_MESSAGES = {
    "empty_expression": "请提供 expression 参数（数学表达式，如 '2 + 3 * 4'）。",
    "empty_query": "请提供 query 参数（要搜的问题）。",
    "empty_web_query": "请提供 query 参数（要查的问题）。",
    "empty_text": "请提供 text 参数（要存进知识库的文字）。",
    "calculate_failed": "计算失败：",
    "knowledge_search_failed": "知识库检索不可用：",
    "knowledge_ingest_failed": "知识库存入不可用：",
    "web_search_failed": "联网检索不可用：",
}


def _bw_judge(phase: str, facts: dict[str, Any],
              errors: dict[str, BaseException]) -> dict[str, Any]:
    """One staged judgement call; a probe exception the
    core selects is re-raised locally in the old order."""
    from src.dual_engine.builtin_wrapper_judgement import judge

    verdict = judge(
        "builtin_wrapper_judgement", {"phase": phase, **facts})
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    return verdict


def _bw_select(tool: str, primary: Any, kwargs: dict[str, Any],
               kw_key: str) -> tuple[Any, str | None]:
    """Probe ``primary or kwargs.get(kw_key) or ""`` then the
    ``str(selected).strip()`` empty gate, in the old order."""
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {"tool": tool}
    selected: Any = ""
    try:
        facts["primary_truthy"] = bool(primary)
        if facts["primary_truthy"]:
            selected = primary
        else:
            kw_value = kwargs.get(kw_key)
            facts["kw_truthy"] = bool(kw_value)
            selected = kw_value if facts["kw_truthy"] else ""
        facts["stripped_nonempty"] = bool(str(selected).strip())
    except Exception as exc:  # probe failure: core selects re-raise
        errors["probe"] = exc
        facts["error_source"] = "probe"
    verdict = _bw_judge("select_gate", facts, errors)
    if verdict["action"] == "fail_empty":
        return None, _BW_MESSAGES[verdict["message_key"]]
    return selected, None


def _bw_outcome(tool: str, result: Any) -> str:
    """Probe ``result.ok`` once; the core selects the _dump
    success form or the per-tool failure prefix."""
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {"tool": tool}
    try:
        facts["ok_truthy"] = bool(result.ok)
    except Exception as exc:  # probe failure: core selects re-raise
        errors["ok_probe"] = exc
        facts["error_source"] = "ok_probe"
    verdict = _bw_judge("outcome_gate", facts, errors)
    if verdict["action"] == "dump":
        return _dump(result.output)
    return f"{_BW_MESSAGES[verdict['message_key']]}{result.error}"


def calculate(expression: str = "", **kwargs: Any) -> str:
    """安全求值数学表达式。"""
    from .builtin import CalculatorTool

    expr, fail_msg = _bw_select("calculate", expression, kwargs, "expr")
    if fail_msg is not None:
        return fail_msg
    tool = CalculatorTool()
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    body = ""
    try:
        body = str(expr)
    except Exception as exc:  # probe failure: core selects re-raise
        errors["probe"] = exc
        facts["error_source"] = "probe"
    _bw_judge("call_gate", facts, errors)
    result = tool.execute(expression=body)
    return _bw_outcome("calculate", result)


# --- dual198 A: plugin-tool judgement sole authority is the TS core
# sidecar/src/plugin-tool-judgement.ts (IPC plugin.tool, global_legacy
# envelope). The seven wrappers below are thin adapters: plugin load
# first (old order), then staged probes in the old order (a failing
# gate never probes later operands) extracting typed facts only
# (probe booleans, equality-probe outcomes, numeric decimal strings,
# probe error kind/source); text/title/unit/timezone strings never
# cross IPC and error text is refilled locally from the verdict.
# Plugin execution and _dump stay Python data plane. Core unavailable
# raises (fail-closed); no verdict is fabricated locally.


def _judge(phase: str, facts: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    """One staged judgement call; a probe exception the
    core selects is re-raised locally in the old order."""
    from src.dual_engine.plugin_tool_judgement import judge

    verdict = judge("plugin_tool_judgement", {"phase": phase, **facts})
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    return verdict


def _select(primary: Any, kwargs: dict[str, Any], key: str,
            empty: Any, facts: dict[str, Any],
            errors: dict[str, BaseException],
            primary_fact: str, kw_fact: str) -> dict[str, Any]:
    """Probe ``primary or kwargs.get(key) or empty`` in the
    old order, recording truthiness facts; returns the
    candidate objects by form for local refill."""
    candidates: dict[str, Any] = {"empty": empty}
    try:
        facts[primary_fact] = bool(primary)
        candidates["primary"] = primary
        if not facts[primary_fact]:
            kw_value = kwargs.get(key)
            candidates["kw"] = kw_value
            facts[kw_fact] = bool(kw_value)
    except Exception as exc:  # probe failure: core selects re-raise
        errors["probe"] = exc
        facts["error_source"] = "probe"
    return candidates


def _picked(candidates: dict[str, Any], form: str,
            primary_form: str) -> Any:
    if form == primary_form:
        return candidates["primary"]
    if form == "kw":
        return candidates["kw"]
    return candidates["empty"]


def _normalize(value: Any, default: str, facts: dict[str, Any],
               errors: dict[str, BaseException]) -> Any:
    """Probe ``(value or default).strip().lower()``."""
    try:
        return (value or default).strip().lower()
    except Exception as exc:  # probe failure: core selects re-raise
        errors["probe"] = exc
        facts["error_source"] = "probe"
        return None


def base64_text(text: str = "", operation: str = "encode", variant: str = "standard", **kwargs: Any) -> str:
    """Base64 / Base64URL 编解码文本（只处理文本，不碰文件）。"""
    plugin = _plugin("base64", "base64.base64_plugin.Base64Plugin")
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    candidates = _select(text, kwargs, "data", "", facts, errors,
                         "text_truthy", "kw_truthy")
    op = None
    if "error_source" not in facts:
        op = _normalize(operation, "encode", facts, errors)
    if "error_source" not in facts:
        try:
            facts["encode_eq"] = bool(op == "encode")
        except Exception as exc:
            errors["probe"] = exc
            facts["error_source"] = "probe"
    verdict = _judge("base64_op", facts, errors)
    body = _picked(candidates, verdict["body_form"], "text")
    if verdict["action"] == "encode":
        return _dump(plugin.encode(body, variant=variant))
    errors, facts = {}, {}
    try:
        facts["decode_eq"] = bool(op == "decode")
    except Exception as exc:
        errors["probe"] = exc
        facts["error_source"] = "probe"
    verdict = _judge("base64_decode", facts, errors)
    if verdict["action"] == "decode":
        return _dump(plugin.decode(body, variant=variant))
    return "operation 只能是 encode 或 decode。"


def hash_text(text: str = "", algorithm: str = "sha256", **kwargs: Any) -> str:
    """算一段文本的哈希摘要（不读文件）。"""
    plugin = _plugin("hash", "hash.hash_plugin.HashPlugin")
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    candidates = _select(text, kwargs, "data", "", facts, errors,
                         "text_truthy", "kw_truthy")
    algo = None
    if "error_source" not in facts:
        algo = _normalize(algorithm, "sha256", facts, errors)
    if "error_source" not in facts:
        try:
            eq_facts = []
            for name in ("md5", "sha1", "sha256", "sha512"):
                matched = bool(algo == name)
                eq_facts.append(matched)
                if matched:
                    break
            facts["algo_eq"] = eq_facts
        except Exception as exc:
            errors["probe"] = exc
            facts["error_source"] = "probe"
    verdict = _judge("hash_gate", facts, errors)
    if verdict["action"] == "fail_algo":
        return "algorithm 只能是 md5 / sha1 / sha256 / sha512。"
    body = _picked(candidates, verdict["body_form"], "text")
    return _dump(plugin.hash(body, algorithm=algo))


def convert_units(value: float = 0, from_unit: str = "", to_unit: str = "", **kwargs: Any) -> str:
    """单位换算（查表，无网络）。"""
    plugin = _plugin("units", "units.units_plugin.UnitsPlugin")
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    src_candidates = _select(from_unit, kwargs, "from", "", facts,
                             errors, "src_truthy", "kw_src_truthy")
    dst_candidates: dict[str, Any] = {"empty": ""}
    if "error_source" not in facts:
        dst_candidates = _select(to_unit, kwargs, "to", "", facts,
                                 errors, "dst_truthy", "kw_dst_truthy")
    if "error_source" not in facts:
        try:
            src_obj = _picked(
                src_candidates,
                "given" if facts["src_truthy"] else
                "kw" if facts.get("kw_src_truthy") else "empty",
                "given")
            facts["src_missing"] = not src_obj
            if not facts["src_missing"]:
                dst_obj = _picked(
                    dst_candidates,
                    "given" if facts["dst_truthy"] else
                    "kw" if facts.get("kw_dst_truthy") else "empty",
                    "given")
                facts["dst_missing"] = not dst_obj
        except Exception as exc:
            errors["probe"] = exc
            facts["error_source"] = "probe"
    verdict = _judge("convert_gate", facts, errors)
    if verdict["action"] == "fail_units":
        return "请提供 from_unit 与 to_unit 参数（如 km → mi）。"
    src = _picked(src_candidates, verdict["src_form"], "given")
    dst = _picked(dst_candidates, verdict["dst_form"], "given")
    errors, facts = {}, {}
    try:
        number = float(value)
        facts = {"value_text": repr(number)}
    except (TypeError, ValueError):
        facts = {"error_kind": "fail"}
    except Exception as exc:
        errors["probe"] = exc
        facts = {"error_kind": "raise", "error_probe": "probe"}
    verdict = _judge("convert_value", facts, errors)
    if verdict["action"] == "fail_value":
        return "value 必须是数字。"
    number = float(verdict["value"])
    return _dump(plugin.convert(number, src, dst))


def timezone_time(
    time_str: str = "",
    from_tz: str = "UTC",
    to_tz: str = "Asia/Shanghai",
    operation: str = "convert",
    **kwargs: Any,
) -> str:
    """时区换算（convert）或报时（now）。"""
    plugin = _plugin("timezone", "timezone.timezone_plugin.TimezonePlugin")
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    op = _normalize(operation, "convert", facts, errors)
    if "error_source" not in facts:
        try:
            facts["now_eq"] = bool(op == "now")
        except Exception as exc:
            errors["probe"] = exc
            facts["error_source"] = "probe"
    verdict = _judge("timezone_op", facts, errors)
    if verdict["action"] == "now":
        errors, facts = {}, {}
        candidates = _select(to_tz, kwargs, "timezone",
                             "Asia/Shanghai", facts, errors,
                             "to_truthy", "kw_truthy")
        verdict = _judge("timezone_now", facts, errors)
        tz = _picked(candidates, verdict["tz_form"], "given")
        return _dump(plugin.get_current_time(tz))
    errors, facts = {}, {}
    candidates = _select(time_str, kwargs, "time", "", facts, errors,
                         "time_truthy", "kw_truthy")
    if "error_source" not in facts:
        try:
            body_obj = _picked(
                candidates,
                "given" if facts["time_truthy"] else
                "kw" if facts.get("kw_truthy") else "empty",
                "given")
            facts["body_missing"] = not body_obj
        except Exception as exc:
            errors["probe"] = exc
            facts["error_source"] = "probe"
    verdict = _judge("timezone_body", facts, errors)
    if verdict["action"] == "fail_time":
        return "请提供 time_str 参数（如 '2026-11-12 12:00:00'）。"
    body = _picked(candidates, verdict["body_form"], "given")
    convert_fn = plugin.convert
    errors, facts = {}, {}
    try:
        facts["from_truthy"] = bool(from_tz)
        if "error_source" not in facts:
            facts["to_truthy"] = bool(to_tz)
    except Exception as exc:
        errors["probe"] = exc
        facts["error_source"] = "probe"
    verdict = _judge("timezone_args", facts, errors)
    from_value = from_tz if verdict["from_form"] == "given" else "UTC"
    to_value = to_tz if verdict["to_form"] == "given" \
        else "Asia/Shanghai"
    return _dump(convert_fn(body, from_value, to_value))


def generate_uuid(version: int = 4, **kwargs: Any) -> str:
    """生成一个 UUID（默认 v4 随机；只算不记，不碰网络/文件）。"""
    plugin = _plugin("uuid", "uuid.uuid_plugin.UuidPlugin")
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    try:
        number = int(version)
        facts = {"version_text": str(number)}
    except (TypeError, ValueError):
        facts = {"error_kind": "fail"}
    except Exception as exc:
        errors["probe"] = exc
        facts = {"error_kind": "raise", "error_probe": "probe"}
    verdict = _judge("uuid_gate", facts, errors)
    if verdict["action"] == "fail_version":
        return "version 只能是 1 / 3 / 4 / 5 / 7。"
    number = int(verdict["version"])
    try:
        result = str(plugin.generate(version=number))
    except Exception as exc:  # noqa: BLE001 - 插件异常转人话，不抛裸错
        _judge("uuid_result", {"failed": True}, {})
        return f"生成 UUID 失败：{exc}"
    _judge("uuid_result", {"failed": False}, {})
    return result


def roman_numeral(
    value: Any = None, operation: str = "to_roman", **kwargs: Any
) -> str:
    """阿拉伯数字 ↔ 罗马数字（1–3999；超范围诚实报错，不编）。"""
    plugin = _plugin(
        "roman_numeral", "roman_numeral.roman_numeral_plugin.RomanNumeralPlugin"
    )
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    op = _normalize(operation, "to_roman", facts, errors)
    if "error_source" not in facts:
        try:
            facts["from_eq"] = bool(op == "from_roman")
        except Exception as exc:
            errors["probe"] = exc
            facts["error_source"] = "probe"
    verdict = _judge("roman_op", facts, errors)
    if verdict["action"] == "from_roman":
        errors, facts = {}, {}
        candidates = _select(value, kwargs, "roman", "", facts,
                             errors, "value_truthy", "kw_truthy")
        body = ""
        if "error_source" not in facts:
            try:
                selected = _picked(
                    candidates,
                    "value" if facts["value_truthy"] else
                    "kw" if facts.get("kw_truthy") else "empty",
                    "value")
                body = str(selected).strip()
                facts["body_nonempty"] = bool(body)
            except Exception as exc:
                errors["probe"] = exc
                facts["error_source"] = "probe"
        verdict = _judge("roman_body", facts, errors)
        if verdict["action"] == "fail_value":
            return "请提供 value 参数（罗马数字，如 'MMXXIV'）。"
        return _dump(plugin.from_roman(body))
    raw = value if value is not None else kwargs.get("number")
    errors, facts = {}, {}
    try:
        number = int(raw)  # type: ignore[arg-type]
        facts = {"value_text": str(number)}
    except (TypeError, ValueError):
        facts = {"error_kind": "fail"}
    except Exception as exc:
        errors["probe"] = exc
        facts = {"error_kind": "raise", "error_probe": "probe"}
    verdict = _judge("roman_value", facts, errors)
    if verdict["action"] == "fail_value":
        return "value 必须是 1–3999 的整数。"
    number = int(verdict["value"])
    return _dump(plugin.to_roman(number))


def make_slug(text: str = "", **kwargs: Any) -> str:
    """标题转 URL slug（纯文本处理，不碰文件）。"""
    plugin = _plugin("slug", "slug.slug_plugin.SlugPlugin")
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    candidates = _select(text, kwargs, "title", "", facts, errors,
                         "text_truthy", "kw_truthy")
    body = ""
    if "error_source" not in facts:
        try:
            selected = _picked(
                candidates,
                "text" if facts["text_truthy"] else
                "kw" if facts.get("kw_truthy") else "empty",
                "text")
            body = str(selected).strip()
            facts["body_nonempty"] = bool(body)
        except Exception as exc:
            errors["probe"] = exc
            facts["error_source"] = "probe"
    verdict = _judge("slug_body", facts, errors)
    if verdict["action"] == "fail_text":
        return "请提供 text 参数（要转 slug 的标题）。"
    max_length = kwargs.get("max_length")
    errors, facts = {}, {"limit_present": max_length is not None}
    if max_length is not None:
        try:
            limit = int(max_length)
            facts["limit_text"] = str(limit)
        except (TypeError, ValueError):
            facts = {"error_kind": "fail"}
        except Exception as exc:
            errors["probe"] = exc
            facts = {"error_kind": "raise", "error_probe": "probe"}
    verdict = _judge("slug_limit", facts, errors)
    if verdict["action"] == "fail_limit":
        return "max_length 必须是整数。"
    limit = None if verdict["limit"] is None else int(verdict["limit"])
    generate_fn = plugin.generate
    return _dump(
        generate_fn(
            body,
            separator=kwargs.get("separator"),
            case=kwargs.get("case"),
            max_length=limit,
        )
    )


def knowledge_search(query: str = "", top_k: int = 4, **kwargs: Any) -> str:
    """搜本地知识库；没配 embedding 时诚实报错，不编结果。"""
    from .builtin import KnowledgeSearchTool

    q, fail_msg = _bw_select("knowledge_search", query, kwargs, "q")
    if fail_msg is not None:
        return fail_msg
    tool = KnowledgeSearchTool()
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    body = ""
    try:
        body = str(q)
        facts["value_text"] = str(int(top_k))
    except Exception as exc:  # probe failure: core selects re-raise
        errors["probe"] = exc
        facts["error_source"] = "probe"
    verdict = _bw_judge("call_gate", facts, errors)
    result = tool.execute(query=body, top_k=int(verdict["value"]))
    return _bw_outcome("knowledge_search", result)


def knowledge_ingest(text: str = "", title: str = "", **kwargs: Any) -> str:
    """把文字存进本地知识库；没配 embedding 时诚实报错，不假装存好。"""
    from .builtin import KnowledgeIngestTool

    body, fail_msg = _bw_select("knowledge_ingest", text, kwargs, "content")
    if fail_msg is not None:
        return fail_msg
    tool = KnowledgeIngestTool()
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    body_text = ""
    title_text = ""
    try:
        body_text = str(body)
        title_text = str(title).strip()
        facts["title_nonempty"] = bool(title_text)
    except Exception as exc:  # probe failure: core selects re-raise
        errors["probe"] = exc
        facts["error_source"] = "probe"
    verdict = _bw_judge("call_gate", facts, errors)
    result = tool.execute(
        text=body_text,
        title=title_text if verdict["title_form"] == "title" else None,
    )
    return _bw_outcome("knowledge_ingest", result)


def web_search(query: str = "", max_results: int = 6, **kwargs: Any) -> str:
    """联网查东西；未开启或检索失败时诚实说明，不编来源。"""
    from .builtin import WebResearchTool

    q, fail_msg = _bw_select("web_search", query, kwargs, "q")
    if fail_msg is not None:
        return fail_msg
    tool = WebResearchTool()
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    body = ""
    try:
        body = str(q)
        facts["value_text"] = str(int(max_results))
    except Exception as exc:  # probe failure: core selects re-raise
        errors["probe"] = exc
        facts["error_source"] = "probe"
    verdict = _bw_judge("call_gate", facts, errors)
    result = tool.execute(query=body, max_results=int(verdict["value"]))
    return _bw_outcome("web_search", result)


def build_plugin_tools() -> List[Tool]:
    """插件安全子集 + 知识库/联网检索的聊天工具（供 ``make_tools`` 注册）。"""
    specs = [
        (
            "jarvis.plugin.calculate", "calculate", "1.0.0",
            "安全求值数学表达式（AST 求值，无 eval）：如 2 + 3 * 4",
            "plugin.calculate",
            {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]},
            calculate,
        ),
        (
            "jarvis.plugin.base64", "base64_text", "1.0.0",
            "Base64 / Base64URL 编解码文本（来源插件 plugins/base64，只处理文本）",
            "plugin.base64",
            {"type": "object", "properties": {
                "text": {"type": "string"},
                "operation": {"type": "string", "enum": ["encode", "decode"], "default": "encode"},
                "variant": {"type": "string", "enum": ["standard", "url_safe"], "default": "standard"},
            }, "required": ["text"]},
            base64_text,
        ),
        (
            "jarvis.plugin.hash", "hash_text", "1.0.0",
            "算文本的哈希摘要 md5/sha1/sha256/sha512（来源插件 plugins/hash）",
            "plugin.hash",
            {"type": "object", "properties": {
                "text": {"type": "string"},
                "algorithm": {"type": "string", "enum": ["md5", "sha1", "sha256", "sha512"], "default": "sha256"},
            }, "required": ["text"]},
            hash_text,
        ),
        (
            "jarvis.plugin.units", "convert_units", "1.0.0",
            "单位换算（来源插件 plugins/units）：如 10 km → mi",
            "plugin.units",
            {"type": "object", "properties": {
                "value": {"type": "number"},
                "from_unit": {"type": "string"},
                "to_unit": {"type": "string"},
            }, "required": ["value", "from_unit", "to_unit"]},
            convert_units,
        ),
        (
            "jarvis.plugin.timezone", "timezone_time", "1.0.0",
            "时区换算或报时（来源插件 plugins/timezone）：operation=convert/now",
            "plugin.timezone",
            {"type": "object", "properties": {
                "time_str": {"type": "string"},
                "from_tz": {"type": "string", "default": "UTC"},
                "to_tz": {"type": "string", "default": "Asia/Shanghai"},
                "operation": {"type": "string", "enum": ["convert", "now"], "default": "convert"},
            }},
            timezone_time,
        ),
        (
            "jarvis.plugin.uuid", "generate_uuid", "1.0.0",
            "生成一个 UUID（来源插件 plugins/uuid；默认 v4）",
            "plugin.uuid",
            {"type": "object", "properties": {
                "version": {"type": "integer", "enum": [1, 3, 4, 5, 7], "default": 4},
            }},
            generate_uuid,
        ),
        (
            "jarvis.plugin.roman_numeral", "roman_numeral", "1.0.0",
            "阿拉伯数字 ↔ 罗马数字（来源插件 plugins/roman_numeral；1–3999）",
            "plugin.roman_numeral",
            {"type": "object", "properties": {
                "value": {"type": ["integer", "string"]},
                "operation": {"type": "string", "enum": ["to_roman", "from_roman"], "default": "to_roman"},
            }, "required": ["value"]},
            roman_numeral,
        ),
        (
            "jarvis.plugin.slug", "make_slug", "1.0.0",
            "标题转 URL slug（来源插件 plugins/slug；纯文本处理）",
            "plugin.slug",
            {"type": "object", "properties": {
                "text": {"type": "string"},
                "separator": {"type": "string", "default": "-"},
                "case": {"type": "string", "enum": ["lower", "upper", "title"]},
                "max_length": {"type": "integer"},
            }, "required": ["text"]},
            make_slug,
        ),
        (
            "jarvis.knowledge.search", "knowledge_search", "1.0.0",
            "搜本地知识库（向量检索）；没配 embedding 时诚实报错，不编结果",
            "knowledge.search",
            {"type": "object", "properties": {
                "query": {"type": "string"},
                "top_k": {"type": "integer", "default": 4},
            }, "required": ["query"]},
            knowledge_search,
        ),
        (
            "jarvis.knowledge.ingest", "knowledge_ingest", "1.0.0",
            "把一段文字存进本地知识库（分块+向量化+入库）；没配 embedding 时诚实报错，不假装存好",
            "knowledge.ingest",
            {"type": "object", "properties": {
                "text": {"type": "string"},
                "title": {"type": "string"},
            }, "required": ["text"]},
            knowledge_ingest,
        ),
        (
            "jarvis.web.search", "web_search", "1.0.0",
            "联网查东西（Hacker News / GitHub / arXiv，返回带来源与时间的真实结果）；被关闭时诚实报错",
            "web.search",
            {"type": "object", "properties": {
                "query": {"type": "string"},
                "max_results": {"type": "integer", "default": 6},
            }, "required": ["query"]},
            web_search,
        ),
        (
            "jarvis.browser.navigate", "browser_navigate", "1.0.0",
            "用真浏览器打开一个 http/https 链接，返回标题与状态；只读浏览，不提交表单",
            "browser.navigate",
            {"type": "object", "properties": {
                "url": {"type": "string"},
                "wait_until": {"type": "string", "default": "domcontentloaded"},
            }, "required": ["url"]},
            browser_navigate,
        ),
        (
            "jarvis.browser.read", "browser_read", "1.0.0",
            "读当前页正文、链接与编号可交互元素 elements（可按 selector 只读一个元素）；未打开页面时诚实报错",
            "browser.read",
            {"type": "object", "properties": {
                "selector": {"type": "string", "default": ""},
            }},
            browser_read,
        ),
        (
            "jarvis.browser.click", "browser_click", "1.0.0",
            "点一个元素（selector 或 browser_read 的 elements index 二选一）；撞上提交控件只回 approval_required，绝不点下去",
            "browser.click",
            {"type": "object", "properties": {
                "selector": {"type": "string", "default": ""},
                "index": {"type": "integer", "default": -1},
            }},
            browser_click,
        ),
        (
            "jarvis.browser.fill", "browser_fill", "1.0.0",
            "给输入框填值（selector 或 elements index 二选一；只改会话内状态，不提交）",
            "browser.fill",
            {"type": "object", "properties": {
                "selector": {"type": "string", "default": ""},
                "value": {"type": "string"},
                "index": {"type": "integer", "default": -1},
            }, "required": ["value"]},
            browser_fill,
        ),
        (
            "jarvis.browser.submit", "browser_submit", "1.0.0",
            "提交表单：approval_id 须在工作流 store 里 approved 且未过期，否则拒绝、不动手",
            "browser.submit",
            {"type": "object", "properties": {
                "approval_id": {"type": "string"},
                "selector": {"type": "string", "default": ""},
            }, "required": ["approval_id"]},
            browser_submit,
        ),
        (
            "jarvis.browser.wait", "browser_wait", "1.0.0",
            "等元素（selector）或文本出现/消失，state=visible/hidden/attached/detached",
            "browser.wait",
            {"type": "object", "properties": {
                "selector": {"type": "string", "default": ""},
                "text": {"type": "string", "default": ""},
                "state": {"type": "string", "default": "visible"},
                "timeout_ms": {"type": "integer", "default": 5000},
            }},
            browser_wait,
        ),
        (
            "jarvis.browser.tabs", "browser_tabs", "1.0.0",
            "多标签：action=list 列标签与下载记录 / switch 切标签 / close 关标签",
            "browser.tabs",
            {"type": "object", "properties": {
                "action": {"type": "string", "default": "list"},
                "index": {"type": "integer", "default": -1},
            }},
            browser_tabs,
        ),
        (
            "jarvis.browser.select", "browser_select", "1.0.0",
            "下拉框选值（selector 或 browser_read 的 elements index；只改会话内状态）",
            "browser.select",
            {"type": "object", "properties": {
                "selector": {"type": "string", "default": ""},
                "value": {"type": "string"},
                "index": {"type": "integer", "default": -1},
            }, "required": ["value"]},
            browser_select,
        ),
        (
            "jarvis.browser.evidence", "browser_evidence", "1.0.0",
            "browser evidence 证据包：动作流水/下载/标签（填入值永不入包，敏感值只记长度与类别）",
            "browser.evidence",
            {"type": "object", "properties": {}},
            browser_evidence,
        ),
        (
            "jarvis.voice.transcribe", "voice_transcribe", "1.0.0",
            "音频文件 -> 文字（本机 faster-whisper，离线；引擎缺失诚实报错）",
            "voice.transcribe",
            {"type": "object", "properties": {
                "audio_path": {"type": "string"},
                "language": {"type": "string", "default": "zh"},
            }, "required": ["audio_path"]},
            voice_transcribe,
        ),
        (
            "jarvis.voice.speak", "voice_speak", "1.0.0",
            "文字 -> wav 文件（默认本机 kokoro-onnx；云端启用时走云端合成、带成本上限；引擎缺失诚实报错）",
            "voice.speak",
            {"type": "object", "properties": {
                "text": {"type": "string"},
                "voice": {"type": "string", "default": ""},
                "speed": {"type": "number", "default": 1.0, "minimum": 0.5, "maximum": 2.0},
                "out_path": {"type": "string", "default": ""},
            }, "required": ["text"]},
            voice_speak,
        ),
        (
            "jarvis.research.deep", "deep_research", "1.0.0",
            "多轮研究：拆子问题 → 多轮搜 + 深读来源 → 带来源引用的报告（只读；X 实时未提供，不含 X 腿）",
            "research.deep",
            {"type": "object", "properties": {
                "question": {"type": "string"},
                "sub_questions": {"type": "array", "items": {"type": "string"}},
                "max_rounds": {"type": "integer", "default": 2},
                "max_results": {"type": "integer", "default": 6},
            }, "required": ["question"]},
            deep_research,
        ),
        (
            "jarvis.media.image", "image_generate", "1.0.0",
            "提示词 -> 一张图（Pollinations 免费免 Key；离线 fallback 为 PIL 程序化渲染）",
            "media.image",
            {"type": "object", "properties": {
                "prompt": {"type": "string"},
                "engine": {"type": "string", "default": "auto"},
                "width": {"type": "integer", "default": 1024},
                "height": {"type": "integer", "default": 1024},
                "seed": {"type": "integer"},
                "out_path": {"type": "string", "default": ""},
            }, "required": ["prompt"]},
            image_generate,
        ),
        (
            "jarvis.media.video", "video_generate", "1.0.0",
            "提示词/图片 -> 一段推镜视频（本机 ffmpeg Ken Burns）",
            "media.video",
            {"type": "object", "properties": {
                "prompt": {"type": "string", "default": ""},
                "image_path": {"type": "string", "default": ""},
                "duration": {"type": "number", "default": 5.0},
                "out_path": {"type": "string", "default": ""},
            }, "required": []},
            video_generate,
        ),
        (
            "jarvis.tools.ocr", "ocr_tesseract", "1.0.0",
            "图片 -> 文字（本机 Tesseract 外部进程）",
            "tools.ocr",
            {"type": "object", "properties": {
                "image_path": {"type": "string"},
                "lang": {"type": "string", "default": "eng"},
            }, "required": ["image_path"]},
            ocr_tesseract,
        ),
        (
            "jarvis.tools.convert", "media_convert_ffmpeg", "1.0.0",
            "音视频/图片格式转换（本机 FFmpeg 外部进程）",
            "tools.convert",
            {"type": "object", "properties": {
                "input_path": {"type": "string"},
                "out_format": {"type": "string", "default": "mp3"},
                "out_path": {"type": "string", "default": ""},
            }, "required": ["input_path"]},
            media_convert_ffmpeg,
        ),
        (
            "jarvis.tools.download", "media_download_ytdlp", "1.0.0",
            "下载音视频（本机 yt-dlp 外部进程，记录可查）",
            "tools.download",
            {"type": "object", "properties": {
                "url": {"type": "string"},
                "kind": {"type": "string", "default": "video"},
            }, "required": ["url"]},
            media_download_ytdlp,
        ),
        (
            "jarvis.tools.map", "map_osm_search", "1.0.0",
            "地点搜索（OpenStreetMap）",
            "tools.map",
            {"type": "object", "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer", "default": 5},
            }, "required": ["query"]},
            map_osm_search,
        ),
        (
            "jarvis.tools.tts_piper", "tts_piper", "1.0.0",
            "文字转语音（本机 Piper 外部进程）",
            "tools.tts_piper",
            {"type": "object", "properties": {
                "text": {"type": "string"},
                "model": {"type": "string", "default": ""},
            }, "required": ["text"]},
            tts_piper,
        ),
        (
            "jarvis.tools.chart", "chart_echarts_spec", "1.0.0",
            "数据转 ECharts 图表规格",
            "tools.chart",
            {"type": "object", "properties": {
                "title": {"type": "string", "default": ""},
                "chart_type": {"type": "string", "default": "bar"},
                "labels": {"type": "array", "items": {"type": "string"}},
                "values": {"type": "array", "items": {"type": "number"}},
            }, "required": ["labels", "values"]},
            chart_echarts_spec,
        ),
        (
            "jarvis.tools.caldav", "caldav_calendar_sync", "1.0.0",
            "CalDAV 外部日历同步进本机库",
            "tools.caldav",
            {"type": "object", "properties": {
                "url": {"type": "string"},
                "username": {"type": "string"},
                "password": {"type": "string"},
            }, "required": ["url", "username", "password"]},
            caldav_calendar_sync,
        ),
        (
            "jarvis.tools.translate_argos", "translate_argos", "1.0.0",
            "离线翻译（Argos Translate）",
            "tools.translate_argos",
            {"type": "object", "properties": {
                "text": {"type": "string"},
                "from_code": {"type": "string", "default": "zh"},
                "to_code": {"type": "string", "default": "en"},
            }, "required": ["text"]},
            translate_argos,
        ),
        (
            "jarvis.tools.image_pillow", "image_pillow_process", "1.0.0",
            "图片缩放/转格式/压缩（Pillow）",
            "tools.image_pillow",
            {"type": "object", "properties": {
                "image_path": {"type": "string"},
                "out_format": {"type": "string", "default": "jpg"},
                "max_width": {"type": "integer", "default": 0},
                "quality": {"type": "integer", "default": 85},
            }, "required": ["image_path"]},
            image_pillow_process,
        ),
        (
            "jarvis.tools.probe", "media_probe_ffprobe", "1.0.0",
            "音视频信息探针（ffprobe）",
            "tools.probe",
            {"type": "object", "properties": {
                "input_path": {"type": "string"},
            }, "required": ["input_path"]},
            media_probe_ffprobe,
        ),
        (
            "jarvis.tools.docx", "document_docx_text", "1.0.0",
            "Word 文档读文字（python-docx）",
            "tools.docx",
            {"type": "object", "properties": {
                "path": {"type": "string"},
            }, "required": ["path"]},
            document_docx_text,
        ),
        (
            "jarvis.tools.xlsx", "data_openpyxl_read", "1.0.0",
            "Excel 表格读行数据（openpyxl）",
            "tools.xlsx",
            {"type": "object", "properties": {
                "path": {"type": "string"},
                "sheet": {"type": "string", "default": ""},
                "max_rows": {"type": "integer", "default": 50},
            }, "required": ["path"]},
            data_openpyxl_read,
        ),
        (
            "jarvis.tools.sqlite", "data_sqlite_readonly", "1.0.0",
            "SQLite 只读查询",
            "tools.sqlite",
            {"type": "object", "properties": {
                "db_path": {"type": "string"},
                "query": {"type": "string"},
                "limit": {"type": "integer", "default": 100},
            }, "required": ["db_path", "query"]},
            data_sqlite_readonly,
        ),
        (
            "jarvis.tools.backup_zip", "backup_zip_create", "1.0.0",
            "文件夹打包 zip 备份",
            "tools.backup_zip",
            {"type": "object", "properties": {
                "source_dir": {"type": "string"},
                "name": {"type": "string", "default": ""},
            }, "required": ["source_dir"]},
            backup_zip_create,
        ),
        (
            "jarvis.tools.http_probe", "network_http_probe", "1.0.0",
            "网址探活",
            "tools.http_probe",
            {"type": "object", "properties": {
                "url": {"type": "string"},
            }, "required": ["url"]},
            network_http_probe,
        ),
        (
            "jarvis.plugin.qrcode", "qrcode", "1.0.0",
            "生成真二维码 PNG（写数据目录）",
            "tools.qrcode",
            {"type": "object", "properties": {
                "text": {"type": "string"},
            }, "required": ["text"]},
            qrcode_generate,
        ),
        (
            "jarvis.tools.notify", "notify_desktop", "1.0.0",
            "桌面通知（notify-send）",
            "tools.notify",
            {"type": "object", "properties": {
                "title": {"type": "string"},
                "body": {"type": "string", "default": ""},
            }, "required": ["title"]},
            notify_desktop,
        ),
    ]
    return [
        Tool(
            tool_id=tool_id,
            name=name,
            version=version,
            description=description,
            capability=capability,
            schema=schema,
            fn=fn,
            risk="LOW",
        )
        for tool_id, name, version, description, capability, schema, fn in specs
    ]


__all__ = [
    "PLUGIN_TOOL_CATALOG",
    "build_plugin_tools",
    "calculate",
    "base64_text",
    "generate_uuid",
    "hash_text",
    "convert_units",
    "make_slug",
    "roman_numeral",
    "timezone_time",
    "knowledge_ingest",
    "knowledge_search",
    "web_search",
    "browser_navigate",
    "browser_read",
    "browser_click",
    "browser_fill",
    "browser_submit",
    "browser_wait",
    "browser_tabs",
    "browser_select",
    "voice_transcribe",
    "voice_speak",
    "image_generate",
    "video_generate",
    "ocr_tesseract",
    "media_convert_ffmpeg",
    "media_download_ytdlp",
    "map_osm_search",
    "tts_piper",
    "chart_echarts_spec",
    "caldav_calendar_sync",
    "translate_argos",
    "image_pillow_process",
    "media_probe_ffprobe",
    "document_docx_text",
    "data_openpyxl_read",
    "data_sqlite_readonly",
    "backup_zip_create",
    "network_http_probe",
    "notify_desktop",
    "qrcode_generate",
]
