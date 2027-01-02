"""Text-tools backend API for the workbench frontend (closure next17).

Patrol libraries were library-layer only: true-installed single exits in
``src.common`` with no daily entry Hughes could reach. This router is the
backend surface the frontend entry will call, batch 1: language detection
(py3langid, BSD-3-Clause), emoji listing/conversion (emoji, BSD-3-Clause),
Japanese kana conversion (jaconv, MIT) and cron description
(cron-descriptor, MIT) -- all reused through their existing single exits,
zero new dependencies, no hand-rolled tables. Batch 2 (closure next19) adds grapheme splitting (uniseg, MIT), code
highlight tokenising (pygments, BSD-2-Clause) and CSS parsing
(tinycss2, BSD-3-Clause) through their existing single exits. Batch 3
(closure next20) adds slug generation (python-slugify, MIT), Chinese
pinyin conversion (pypinyin, MIT) and fuzzy matching (RapidFuzz, MIT)
through their existing single exits. Batch 4 (closure next22) adds
mojibake repair (ftfy, Apache-2.0), English inflection (inflect, MIT)
and phonetic encoding (jellyfish, MIT) through their existing single
exits. Batch 5 (closure next23) adds natural sorting (natsort, MIT),
safe filename generation (pathvalidate, MIT) and human duration
parsing (pytimeparse2, MIT) through their existing single exits.
Batch 6 (closure next24) adds human-readable size formatting
(humanize, MIT), keyword extraction/replacement (flashtext, MIT)
and template field extraction (parse, MIT) through their existing
single exits.
Batch 7 (closure next25) adds JSON querying (jmespath, MIT),
public-suffix domain splitting (tldextract, BSD-3-Clause) and
Base58 encoding (base58, MIT) through their existing single exits.
Batch 8 (closure next26) adds BCP 47 language-tag standardisation
(langcodes, MIT), SQL text summary (sqlparse, BSD-3-Clause) and
Hijri/Gregorian date conversion (hijridate, MIT) through their
existing single exits. Batch 9 (closure next27) adds CSS colour
conversion (webcolors, BSD-3-Clause), WGS84 geodesic distance/bearing
(geographiclib, MIT) and UTM/WGS84 conversion (utm, MIT) through
their existing single exits. Batch 10
(closure next28) adds sun/moon times (astral, Apache-2.0), public
holidays (holidays, MIT) and localized date/currency/decimal
formatting (Babel, BSD-3-Clause) through their existing single exits.
Batch 11 (closure next29) adds word stemming (snowballstemmer,
BSD-3-Clause), physical unit conversion (pint, BSD-3-Clause) and
structural data diff (deepdiff, MIT) through their existing single
exits.
Batch 12 (audit-monetise wiring9) adds phone number parsing
(phonenumberslite, Apache-2.0) through its existing single exit.
Batch 13 (audit-monetise wiring10) adds comment-preserving YAML
config editing (ruamel.yaml, MIT) through its existing single exit.
Batch 14 (audit-monetise wiring11) adds Chinese word segmentation
and TF-IDF keywords (jieba, MIT) through its existing single exit.
Batch 15 (audit-monetise wiring12) adds terminal display width
(wcwidth, MIT) through its existing single exit.
Batch 16 (audit-monetise wiring14) adds barcode SVG generation
(python-barcode, MIT) through its existing single exit.
Batch 17 (audit-monetise wiring15) adds order-preserving dedupe
(ordered-set, MIT) through its existing single exit.
Batch 18 (audit-monetise wiring16) adds JSON Lines parse/dump
(jsonlines, BSD-3-Clause) through its existing single exit.
Batch 19 (audit-monetise wiring17) adds immutable mapping
snapshots (immutabledict, MIT) through its existing single exit.
Remaining patrol libraries still have no daily entry: owed, stated in
docs/CLOSURE-NEXT29-20261229.md, not hidden by this batch.

Frontend entry landed b358 (tools view panel, desktop+mobile mounts,
catalog-driven list, shared text/options fields, per-tool run button);
real backend cutover is still owed before Hughes can run it live.
Invalid input fails closed with 400 (the single exits return None);
unknown tools return 404, never fake results.

Auth: mounted in gateway main with ``Depends(_require_human)`` at the
include_router layer, same gate as real-jobs.
"""
from __future__ import annotations

from typing import Any, Callable, Dict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from src.common.policy_value import DOT_SEGMENTS

router = APIRouter(prefix="/v1/text-tools", tags=["text-tools"])

# (id, title, library, licence)
_CATALOG = [
    ("language-detect", "文字语言识别", "py3langid", "BSD-3-Clause"),
    ("emoji-list", "Emoji 清单与转换", "emoji", "BSD-3-Clause"),
    ("kana-convert", "日文假名转换", "jaconv", "MIT"),
    ("cron-describe", "定时表达式说人话", "cron-descriptor", "MIT"),
    ("grapheme-split", "用户感知字符切分", "uniseg", "MIT"),
    ("code-highlight", "代码高亮分词", "pygments", "BSD-2-Clause"),
    ("css-parse", "CSS 样式表解析", "tinycss2", "BSD-3-Clause"),
    ("slug-text", "网址/文件名 Slug", "python-slugify", "MIT"),
    ("pinyin-convert", "中文转拼音", "pypinyin", "MIT"),
    ("fuzzy-match", "模糊匹配", "RapidFuzz", "MIT"),
    ("text-repair", "乱码文字修复", "ftfy", "Apache-2.0"),
    ("english-inflect", "英文单复数与数字读法", "inflect", "MIT"),
    ("phonetic-code", "英文发音编码", "jellyfish", "MIT"),
    ("natural-sort", "自然排序", "natsort", "MIT"),
    ("safe-filename", "安全文件名", "pathvalidate", "MIT"),
    ("duration-parse", "时长文字解析", "pytimeparse2", "MIT"),
    ("human-format", "文件大小说人话", "humanize", "MIT"),
    ("keyword-extract", "关键词提取与替换", "flashtext", "MIT"),
    ("template-extract", "模板字段提取", "parse", "MIT"),
    ("json-query", "JSON 数据查询", "jmespath", "MIT"),
    ("domain-split", "域名公共后缀拆分", "tldextract", "BSD-3-Clause"),
    ("base58-codec", "Base58 编解码", "base58", "MIT"),
    ("language-tag", "语言标签规范化", "langcodes", "MIT"),
    ("sql-summary", "SQL 文本摘要", "sqlparse", "BSD-3-Clause"),
    ("hijri-calendar", "伊斯兰历与公历转换", "hijridate", "MIT"),
    ("css-color", "CSS 颜色名/十六进制/RGB 互转", "webcolors", "BSD-3-Clause"),
    ("geo-distance", "两地大地线距离与方位角", "geographiclib", "MIT"),
    ("utm-convert", "UTM 与经纬度互转", "utm", "MIT"),
    ("sun-times", "日出日落与月相", "astral", "Apache-2.0"),
    ("holiday-calendar", "各国公共节假日", "holidays", "MIT"),
    ("locale-format", "本地化日期/货币/数字格式", "Babel", "BSD-3-Clause"),
    ("word-stem", "多语言词干提取", "snowballstemmer", "BSD-3-Clause"),
    ("unit-convert", "物理单位换算", "pint", "BSD-3-Clause"),
    ("data-diff", "嵌套数据结构差异", "deepdiff", "MIT"),
    ("phone-parse", "电话号码解析与校验", "phonenumberslite", "Apache-2.0"),
    ("yaml-edit", "YAML 配置保注释改值", "ruamel.yaml", "MIT"),
    ("zh-segment", "中文分词与关键词", "jieba", "MIT"),
    ("display-width", "文字显示宽度", "wcwidth", "MIT"),
    ("barcode-generate", "条码生成（SVG）", "python-barcode", "MIT"),
    ("ordered-unique", "保序去重（每行一项）", "ordered-set", "MIT"),
    ("jsonl-codec", "JSON Lines 解析与生成", "jsonlines", "BSD-3-Clause"),
    ("frozen-mapping", "只读映射快照（JSON 对象）", "immutabledict", "MIT"),
    ("dead-code-scan", "Python 死代码扫描（未用函数/变量）", "vulture", "MIT"),
    ("file-type-sniff", "文件真实类型识别（粘贴 base64）", "filetype", "MIT"),
    ("graph-path", "关系图最短路径（每行一条边）", "networkx", "BSD-3-Clause"),
    ("cbor-codec", "CBOR 二进制编解码（JSON 与 base64 互转）", "cbor2", "MIT"),
    ("code-complexity", "Python 函数圈复杂度（分支越多越难维护）", "radon", "MIT"),
    ("json-patch", "JSON Patch 制作与应用（RFC 6902）", "jsonpatch", "BSD-3-Clause"),
    ("grammar-parse", "EBNF 语法解析（粘贴文字+options.grammar）", "lark", "MIT"),
    ("brotli-codec", "Brotli 压缩（文字与 base64 互转）", "brotli", "MIT"),
    ("semver-compare", "语义化版本解析与比较（SemVer）", "semver",
     "BSD-3-Clause"),
    ("interval-overlap", "时间段重叠查询（每行 起 止 名称）", "intervaltree",
     "Apache-2.0"),
    ("sql-transpile", "SQL 方言互转（如 MySQL 转 PostgreSQL）", "sqlglot",
     "MIT"),
    ("brace-expand", "花括号展开（一式生成多个文件名）", "bracex", "MIT"),
    ("short-id", "数字生成短 ID（可还原，非加密）", "sqids", "MIT"),
    ("poly-solve", "多项式精确求根与因式分解（输入系数）", "sympy",
     "BSD-3-Clause"),
    ("msgpack-codec", "MessagePack 二进制编解码（JSON 与 base64 互转）",
     "msgpack", "Apache-2.0"),
    ("chinese-numerals", "中文数字与人民币大写（数字与中文互转）",
     "cn2an", "MIT"),
    ("chinese-script", "简繁中文互转（含台湾/香港用词）",
     "opencc-python-reimplemented", "Apache-2.0"),
    ("zstd-codec", "Zstandard 压缩（文字与 base64 互转）", "zstandard",
     "BSD-3-Clause"),
    ("plus-code", "Plus Code 位置码（经纬度与位置码互转）",
     "openlocationcode", "Apache-2.0"),
    ("lunar-calendar", "农历公历互转（含闰月、生肖、干支）",
     "borax", "MIT"),
    ("lz4-codec", "LZ4 压缩（文字与 base64 互转）", "lz4",
     "BSD-3-Clause"),
    ("cjk-spacing", "中英混排加空格", "pangu", "MIT"),
    ("snappy-codec", "Snappy 压缩（文字与 base64 互转）", "python-snappy",
     "BSD-3-Clause"),
    ("china-id-check", "身份证号码校验（只回地区/生日/性别，不回号码）",
     "id-validator", "MIT"),
    ("dns-name", "DNS 域名规范化与记录类型互查（离线，不联网查询）",
     "dnspython", "ISC"),
    ("china-workday", "中国法定工作日与调休查询（输入日期）",
     "chinese-calendar", "MIT"),
    ("idna-host", "国际域名转 punycode 并查假 A-label/不可见字符拼写",
     "idna", "BSD-3-Clause"),
    ("rtf-to-text", "RTF 富文本转纯文本（粘贴 RTF 文档）",
     "striprtf", "BSD-3-Clause"),
    ("json5-parse", "JSON5 配置解析转标准 JSON（带注释/尾逗号的配置）",
     "json5", "Apache-2.0"),
    ("html-sanitize", "HTML 安全清洗（去掉脚本/点击事件/危险链接）",
     "nh3", "MIT"),
    ("price-extract", "报价文字抽价格（粘贴供应商报价抽金额与币种）",
     "price-parser", "BSD-3-Clause"),
    ("natural-date", "自然日期转具体日期（明天/3天后/2026年12月31日）",
     "dateparser", "BSD-3-Clause"),
    ("sortable-id", "时间可排序 ID（ULID 生成与解时间）",
     "python-ulid", "MIT"),
    ("fast-fingerprint", "内容快速指纹（去重/缓存键/变更检测，非安全哈希）",
     "xxhash", "BSD-2-Clause"),
    ("payment-check", "收款账号校验（IBAN/银行卡号，只回是否有效不回号码）",
     "validators", "MIT"),
    ("safe-calc", "安全计算器（输入算式算结果，报价算账用）",
     "simpleeval", "MIT"),
    ("sorted-list", "清单排序（每行一项，供应商名/价格表排序用）",
     "sortedcontainers", "Apache-2.0"),
    ("currency-convert", "汇率换算（输入金额，按欧洲央行历史汇率换币种，"
     "报价换汇用）", "CurrencyConverter", "Apache-2.0"),
    ("nested-extract", "嵌套数据按路径抽取（粘贴 JSON，options path 填"
     " a.b.*.c 抽字段，供应商接口数据用）", "glom", "BSD-3-Clause"),
    ("url-check", "网址校验与拆解（粘贴供应商/买家链接，查真假域名、"
     "端口与路径，防假冒链接）", "yarl", "Apache-2.0"),
    ("template-render", "模板文字渲染（粘贴报价信/消息模板，"
     "options context 填 {{ name }} 占位的值，沙箱渲染防乱执行）",
     "jinja2", "BSD-3-Clause"),
    ("xml-check", "XML 校验与拆解（粘贴供应商/买家 XML，硬化解析"
     "拒 DOCTYPE/实体，拆根标签/子标签/元素数）",
     "lxml", "BSD-3-Clause"),
    ("env-check", "配置文本校验（粘贴 .env 配置，只列键名与个数，"
     "值不回显防密钥外泄，查配置齐不齐用）",
     "python-dotenv", "BSD-3-Clause"),
    ("header-check", "HTTP 头校验（粘贴请求/响应头，每行 名: 值，"
     "只列头名与重复/冲突，值不回显防令牌外泄）",
     "multidict", "Apache-2.0"),
    ("pe-check", "Windows 程序校验（粘贴 .exe/.dll 的 base64，"
     "查架构/DLL还是EXE/节表/导入DLL，验安装包用，绝不执行）",
     "pefile", "MIT"),
    ("html-date", "网页发布日期提取（粘贴网页 HTML，抽发布时间，"
     "查供应商/买家页面新旧用，不抓取网址）",
     "htmldate", "Apache-2.0"),
    ("font-check", "字体文件校验（粘贴 .ttf/.otf/.woff 字体的 base64，"
     "查字体名/字形数/字符覆盖，验供应商给的字体文件用，只查不安装）",
     "fontTools", "MIT"),
    ("distro-check", "Linux 发行版识别（粘贴 /etc/os-release 内容，"
     "查发行版名/版本/家族，远程排查机器环境用）",
     "distro", "Apache-2.0"),
    ("tz-lookup", "经纬度查时区（输入 纬度, 经度，离线查 IANA 时区名）",
     "tzfpy", "MIT"),
    ("html-select", "网页内容提取（粘贴网页 HTML，用 CSS/XPath"
     "选择器抽价格/链接/标题，不抓取网址）",
     "parsel", "BSD-3-Clause"),
    ("audio-tag-check", "音频文件检查（粘贴 MP3/FLAC/OGG/WAV 的"
     " base64，查时长/码率/采样率/标签有无，不回显标题艺人）",
     "tinytag", "MIT"),
    ("email-check", "邮箱格式校验（粘贴买家邮箱，查格式对不对并规范化，"
     "只验语法不查 DNS、不发邮件）",
     "email-validator", "Unlicense"),
    ("sandbox-check", "云沙箱状态（E2B 是否已配置，只查状态不执行代码，"
     "不回显密钥）", "e2b", "MIT"),
    ("langfuse-check", "LLM 追踪状态（Langfuse SDK 是否已配置，只查状态"
     "不发数据、不回显密钥，企业版 ee 不拿）", "langfuse", "MIT"),
    ("langgraph-check", "LangGraph 状态（MIT 官方包钉版与不作第二"
     "Agent 权威结论，只查状态不跑图、不调模型）",
     "langgraph", "MIT"),
    ("temporal-check", "Temporal 状态（MIT 官方包钉版与不作第二"
     "持久工作流权威结论，DBOS 留唯一持久面，只查状态不跑"
     "工作流、不连服务器）",
     "temporalio", "MIT"),
    ("pipecat-check", "Pipecat 状态（BSD-2-Clause 官方包钉版与"
     "不作第二实时语音管线权威结论，现语音管线留唯一权威，"
     "只查状态不跑管线、不录音）",
     "pipecat-ai", "BSD-2-Clause"),
    ("livekit-agents-check", "LiveKit Agents 状态（Apache-2.0 "
     "官方包钉版与不作第二实时语音权威结论，livekit-api 留"
     "房间/令牌 SDK，只查状态不跑智能体、不连服务器）",
     "livekit-agents", "Apache-2.0"),
    ("docling-doc", "Docling 文档校验（粘贴 DoclingDocument JSON，"
     "验结构并渲染 Markdown，只装 slim 基础版不带 OCR 模型）",
     "docling-slim", "MIT"),
    ("sherpa-check", "语音引擎状态（sherpa-onnx 唤醒词/声纹引擎"
     "装没装、版本多少，只查状态不加载原生库不录音）",
     "sherpa-onnx", "Apache-2.0"),
    ("garak-check", "红队扫描状态（NVIDIA garak 开发期 LLM 红队"
     "装没装、版本多少，只查状态不运行扫描，只对自有/授权目标）",
     "garak", "Apache-2.0"),
    ("whisper-cpp-check", "离线语音识别后路状态（whisper.cpp 绑定"
     "pywhispercpp 装没装、版本多少，只查状态不加载原生库不录音，"
     "faster-whisper 仍是首选）", "pywhispercpp", "MIT"),
    ("opik-check", "大模型评估指标状态（Opik 本地启发式指标唯一"
     "权威、钉版遥测硬关，只查状态不跑评估不连服务器，"
     "OTel 仍是唯一追踪权威）", "opik", "Apache-2.0"),
    ("tauri-check", "桌面壳预置状态（Tauri 钉版预置、"
     "Apache-2.0 OR MIT，只查状态不构建不运行，"
     "pywebview 仍是唯一随包桌面壳）", "tauri",
     "Apache-2.0 OR MIT"),
    ("netbird-check", "组网客户端预置状态（NetBird 客户端"
     "钉版预置、BSD-3-Clause，只查状态不连组网，"
     "服务端 AGPLv3 不随包不运行）", "netbird",
     "BSD-3-Clause"),
    ("gws-check", "Google Workspace 命令行预置状态（gws 钉版"
     "预置、Apache-2.0，只查状态不读凭据不连 Google，"
     "连接应用中心仍是唯一凭据权威）",
     "google-workspace-cli", "Apache-2.0"),
    ("spec-kit-check", "规格脚手架预置状态（spec-kit 钉版"
     "预置、MIT，只查状态不生成不驱动 agent，"
     "Jarvis 任务/计划流仍是运行权威）", "spec-kit",
     "MIT"),
    ("msgspec-check", "序列化预置状态（msgspec 钉版预置、"
     "BSD-3-Clause，只查状态不导入不序列化，"
     "json_codec pydantic-core 仍是唯一 JSON 权威）",
     "msgspec", "BSD-3-Clause"),
    ("aiofiles-check", "异步文件预置状态（aiofiles 钉版预置、"
     "Apache-2.0，只查状态不导入不读写文件，"
     "同步 pathlib 仍是随包文件权威）", "aiofiles",
     "Apache-2.0"),
    ("a2ui-check", "智能体界面协议预置状态（a2ui 钉版预置、"
     "Apache-2.0，只查状态不导入不渲染，"
     "定版工作台仍是唯一界面权威）", "a2ui",
     "Apache-2.0"),
    ("ag-ui-check", "智能体事件协议预置状态（ag-ui 钉版预置、"
     "MIT，只查状态不导入不发事件，"
     "event_value 仍是唯一事件判定权威）", "ag-ui",
     "MIT"),
    ("assistant-ui-check", "聊天界面原语预置状态（assistant-ui "
     "钉版预置、MIT，只查状态不导入不渲染，"
     "定版工作台仍是唯一界面权威）", "assistant-ui",
     "MIT"),
    ("anarlog-check", "会议笔记预置状态（anarlog 钉版预置、"
     "MIT 社区层 enterprise 排除，只查状态不运行不录音，"
     "note_value 仍是唯一会议捕获判定权威）", "anarlog",
     "MIT"),
    ("astryx-check", "设计系统预置状态（astryx 钉版预置、"
     "MIT，只查状态不导入不渲染，"
     "定版工作台仍是唯一界面权威）", "astryx",
     "MIT"),
    ("caddy-check", "HTTPS 服务器预置状态（caddy 钉版预置、"
     "Apache-2.0，只查状态不运行不暴露，"
     "proxy_value 仍是唯一 HTTPS 暴露判定权威）", "caddy",
     "Apache-2.0"),
    ("caveman-check", "上下文压缩预置状态（caveman 钉版预置、"
     "Apache-2.0，只查状态不运行不改流量，"
     "context_value 仍是唯一压缩保真判定权威）", "caveman",
     "Apache-2.0"),
    ("conductor-check", "持久工作流预置状态（conductor 钉版预置、"
     "Apache-2.0，只查状态不运行不连服务器，"
     "workflow_value 仍是唯一恢复判定权威）", "conductor",
     "Apache-2.0"),
    ("excalidraw-check", "白板预置状态（excalidraw 钉版预置、"
     "MIT，只查状态不导入不渲染，"
     "定版工作台仍是唯一界面权威）", "excalidraw",
     "MIT"),
    ("geopy-check", "地理编码预置状态（geopy 钉版预置、"
     "MIT，只查状态不运行不联网编码，"
     "geo_distance 仍是唯一大地线判定权威）", "geopy",
     "MIT"),
    ("google-skills-check", "谷歌技能集预置状态（google/skills 钉版预置、"
     "Apache-2.0，只查状态不拉取不批量导入，"
     "skill_frontmatter 仍是唯一技能前置判定权威）", "google/skills",
     "Apache-2.0"),
    ("home-assistant-check", "家居平台预置状态（home-assistant 钉版预置、"
     "Apache-2.0，只查状态不运行不连真设备，"
     "automation_value 仍是唯一家居自动化准入判定权威）", "home-assistant",
     "Apache-2.0"),
    ("last30days-check", "近30天研究预置状态（last30days 钉版预置、"
     "MIT，只查状态不拉取不读浏览器cookie，"
     "research_value 仍是唯一近期信号研究准入判定权威）", "last30days",
     "MIT"),
    ("leaflet-check", "地图预置状态（leaflet 钉版预置、"
     "BSD-2-Clause，只查状态不运行不拉瓦片，"
     "定版工作台仍是唯一界面权威、geojson_summary 仍是唯一GeoJSON判定权威）", "leaflet",
     "BSD-2-Clause"),
    ("loguru-check", "日志预置状态（loguru 钉版预置、"
     "MIT，只查状态不运行，"
     "structlog 仍是唯一结构化日志权威、log_value 仍是唯一日志形状判定权威）", "loguru",
     "MIT"),
    ("mermaid-check", "图示预置状态（mermaid 钉版预置、"
     "MIT，只查状态不运行不渲染，"
     "定版工作台仍是唯一界面权威、render_value 仍是唯一设计组件判定权威）", "mermaid",
     "MIT"),
    ("miniskydive-check", "桌面代理预置状态（miniskydive 钉版预置、"
     "Apache-2.0，只查状态不运行不执行桌面动作，"
     "screen_value 仍是唯一发帧判定权威、审批门仍是唯一执行权威）", "miniskydive",
     "Apache-2.0"),
    ("obsidian-skills-check", "笔记技能预置状态（obsidian-skills 钉版预置、"
     "MIT，只查状态不运行不碰 vault，"
     "note_value 仍是唯一 vault 写入准入权威、技能目录仍是唯一随包技能权威）", "obsidian-skills",
     "MIT"),
    ("open-code-review-check", "代码审查预置状态（open-code-review 钉版预置、"
     "Apache-2.0，只查状态不运行不跑审查不外发评论，"
     "agent_value 仍是唯一审查准入权威、审批门仍是唯一对外权威）", "open-code-review",
     "Apache-2.0"),
    ("pansalegrand-check", "桌面副驾预置状态（pansalegrand 钉版预置、"
     "Apache-2.0，只查状态不运行不执行桌面动作，"
     "审批门仍是唯一执行权威、screen_value/interrupt 仍是唯一发帧/打断判定权威）", "pansalegrand",
     "Apache-2.0"),
    ("pendulum-check", "日期时间预置状态（pendulum 钉版预置、"
     "MIT，只查状态不运行不解析日期，"
     "date_parse/iso_time 仍是唯一日期/ISO 解析权威）", "pendulum",
     "MIT"),
    ("pyinstrument-check", "性能剖析预置状态（pyinstrument 钉版预置、"
     "BSD-3-Clause，只查状态不运行不剖析随包代码，"
     "随包性能门仍是唯一性能判定权威）", "pyinstrument",
     "BSD-3-Clause"),
    ("textual-check", "终端界面预置状态（textual 钉版预置、"
     "MIT，只查状态不运行不建 TUI，"
     "定版工作台仍是唯一随包界面权威、terminal_value "
     "仍是唯一终端判定权威）", "textual",
     "MIT"),
    ("watchdog-check", "文件监视预置状态（watchdog 钉版预置、"
     "Apache-2.0，只查状态不运行不监视随包路径，"
     "watch_value 仍是唯一 watchdog/监视形状判定权威）",
     "watchdog",
     "Apache-2.0"),
    ("xmltodict-check", "XML字典预置状态（xmltodict 钉版预置、"
     "MIT，只查状态不运行不解析随包 XML，"
     "xml_parse 仍是唯一随包 XML 解析权威）", "xmltodict",
     "MIT"),
    ("stitch-skills-check", "设计技能预置状态（stitch-skills 钉版预置、"
     "Apache-2.0，只查状态不运行不连 Stitch MCP 不批量导入技能，"
     "Jarvis 技能目录仍是唯一随包技能权威、审批门仍是唯一对外权威）",
     "stitch-skills",
     "Apache-2.0"),
    ("security-audit-skill-check", "安全审计技能预置状态（security-audit-skill 钉版预置、"
     "MIT，只查状态不运行不跑审计不调模型，"
     "Jarvis 技能目录仍是唯一随包技能权威、审批门仍是唯一对外权威）",
     "security-audit-skill",
     "MIT"),
    ("uptime-kuma-check", "可用性监控预置状态（uptime-kuma 钉版预置、"
     "MIT，只查状态不运行不启服务器不发通知，"
     "monitor_value/health_value 仍是唯一随包监控/健康判定权威）",
     "uptime-kuma",
     "MIT"),
    ("utm-check", "UTM 坐标库状态（utm 随包库、"
     "MIT，只查状态不运行，转换走 utm-convert，"
     "utm_convert 仍是唯一随包 UTM 转换权威、geo_distance 仍是唯一大地线权威）",
     "utm",
     "MIT"),
    ("webcolors-check", "CSS 颜色库状态（webcolors 随包库、"
     "BSD-3-Clause，只查状态不运行，转换走 css-color，"
     "css_color 仍是唯一随包 CSS 颜色权威、render_value 仍是唯一渲染判定权威）",
     "webcolors",
     "BSD-3-Clause"),
    ("livekit-check", "实时语音房间状态（LiveKit SDK 装没装、"
     "版本多少、密钥配没配，只查状态不回显密钥不连服务器，"
     "建房间/发令牌须批准）", "livekit-api", "Apache-2.0"),
    ("promptfoo-check", "大模型评测（promptfoo 唯一断言权威、"
     "钉版遥测硬关；输入 run 真跑固定确定性套件 echo 无模型"
     "不花钱，输入 status 查状态；模型评分须批准）",
     "promptfoo", "MIT"),
    ("context7-check", "库文档检索（Context7 官方 MCP 钉版、"
     "MIT；输入 probe 本机真启官方服务器查工具表不带密钥"
     "不查文档，输入 status 查状态；联网查文档须启用预置）",
     "@upstash/context7-mcp", "MIT"),
    ("graphiti-check", "时序记忆图谱（Graphiti 官方包钉版、"
     "Apache-2.0，记忆内核唯一权威下的图谱后端；输入 run "
     "在隔离临时图真跑存/查/隔离/失效不联网不用模型，"
     "输入 status 查状态）", "graphiti-core[relate]", "Apache-2.0"),
    ("hindsight-check", "记忆客户端状态（Hindsight 官方客户端"
     "钉版、MIT，只装客户端默认关不建第二记忆真相；输入 "
     "probe 只查自配服务器版本不读不写记忆，输入 status "
     "查状态；真服务器未验）", "hindsight-client", "MIT"),
    ("scrapling-check", "网页抓取状态（Scrapling 钉版预置、"
     "自适应元素重定位，只查状态不抓取不联网，运行抓取须批准）",
     "scrapling", "BSD-3-Clause"),
    ("qdrant-check", "向量检索状态（Qdrant 官方客户端钉版、"
     "mem0 可选后端与 Docker 基础设施，只查状态不连接不检索，"
     "知识向量索引仍本地 SQLite）", "qdrant-client", "Apache-2.0"),
    ("paddleocr-check", "OCR 状态（PaddleOCR 钉版预置、"
     "只查状态不识字不读文档，运行 OCR 须批准）",
     "paddleocr", "Apache-2.0"),
    ("funasr-check", "语音识别状态（FunASR 钉版预置、"
     "只查状态不转写不读音频，运行识别须批准）",
     "funasr", "MIT"),
    ("lightrag-check", "图谱检索状态（LightRAG 钉版预置、"
     "只查状态不检索不读文档，运行检索须批准）",
     "lightrag", "MIT"),
    ("litellm-check", "模型网关状态（LiteLLM 钉版预置、"
     "只查状态不路由不读密钥，运行路由须批准）",
     "litellm", "MIT"),
    ("ragflow-check", "文档检索状态（RAGFlow 钉版预置、"
     "只查状态不检索不读文档，运行检索须批准）",
     "ragflow", "Apache-2.0"),
    ("browser-use-check", "浏览器智能体状态（Browser Use 钉版预置、"
     "只查状态不启动浏览器不读网页，遥测默认开须硬关，"
     "运行浏览器任务须批准）",
     "browser-use", "MIT"),
    ("rea-check", "逆向分析状态（REA 钉版预置、只查状态不安装"
     "不运行不碰目标，自有/授权系统专用，运行须批准）",
     "rea-agents", "MIT"),
    ("five-pages-check", "五页热门装没装（连接应用/技能/工具/"
     "聊天渠道/记忆知识热门开源逐家真探测装没装、许可证、"
     "风险与默认开关，微信桥封号风险默认关）",
     "hindsight-client", "MIT"),
    ("doc-to-markdown", "文档转 Markdown（粘贴 PDF/Word/PPT/HTML 文件的"
     " base64，options format 填 pdf/docx/pptx/html/csv/json，"
     "转成 Markdown 喂给贾维斯读，不抓网址不上云）",
     "markitdown", "MIT"),
    ("cosine-similarity", "向量相似度（两行各贴一个向量，逗号或空格分隔，"
     "查两组数据方向有多像，-1 到 1，1 为完全同向）",
     "numpy", "BSD-3-Clause"),
    ("disk-cache-check", "磁盘缓存校验（粘贴 JSON 对象，临时缓存写入再读回"
     "验完整性，查供应商数据能不能安全缓存用，只用临时目录不留数据）",
     "diskcache", "Apache-2.0"),
    ("path-glob-check", "受保护路径检查（粘贴 JSON 路径与保护模式，"
     "删文件/移动文件前查会不会碰到受保护文件）",
     "wcmatch", "MIT"),
    ("oid-check", "OID 标识校验与 DER 编码（粘贴证书/算法 OID 如"
     " 1.2.840.113549.1.1.11，查弧段合不合法并给出 DER 十六进制，"
     "验供应商证书标识用）",
     "pyasn1", "BSD-2-Clause"),
    ("http-response-check", "HTTP 响应校验（粘贴原始 HTTP/1.1 响应，"
     "查状态码/头名/正文字节数，头值与正文不回显，调供应商接口用）",
     "h11", "MIT"),
    ("cdp-method-check", "浏览器协议方法查（填 Page.navigate 这类"
     " Chrome DevTools 方法名，查它要哪些参数；只查协议不连浏览器"
     "不控真 Chrome）", "cdp-use", "MIT"),
    ("cua-check", "电脑操作状态（Cua 电脑使用接口钉版与遥测硬关"
     "开关，只查状态不控制桌面、不启动虚拟机）",
     "cua-computer", "MIT"),
    ("chrome-devtools-check", "Chrome 调试状态（Google 官方 "
     "Chrome DevTools MCP 钉版与硬化开关，只查状态不启动浏览器"
     "不连 Chrome，网络头脱敏、用量统计关）",
     "chrome-devtools-mcp", "BSD-3-Clause"),
    ("github-mcp-check", "GitHub MCP 状态（GitHub 官方 MCP "
     "钉版与只读开关，只查状态不启动 Docker、不连 GitHub、"
     "不读令牌）",
     "github-mcp-server", "MIT"),
    ("keycloak-check", "Keycloak 身份状态（Apache-2.0 官方镜像 "
     "钉版与选一结论，只查状态不启动 Docker、不连 realm、"
     "不读账号）",
     "keycloak", "Apache-2.0"),
    ("infisical-check", "Infisical 密钥状态（MIT 官方镜像钉版"
     "与 ee 关闭结论，只查状态不启动 Docker、不连账号、"
     "不读密钥）",
     "infisical", "MIT"),
    ("ntfy-check", "ntfy 通知状态（双许可选 Apache-2.0 官方镜像"
     "钉版，只查状态不启动 Docker、不连主题、不发消息）",
     "ntfy", "Apache-2.0"),
    ("valkey-check", "Valkey 缓存状态（BSD-3 官方镜像钉版与"
     "Redis 服务端 AGPL 裁定，只查状态不启动 Docker、不连服务器）",
     "valkey", "BSD-3-Clause"),
    ("gitleaks-check", "Gitleaks 密钥扫描状态（MIT 官方包钉版"
     "与硬门结论，只查状态不执行扫描、不读密钥）",
     "gitleaks", "MIT"),
    ("trivy-check", "Trivy 漏洞扫描状态（Apache-2.0 官方镜像"
     "钉版与硬门结论，只查状态不启动 Docker、不扫目标）",
     "trivy", "Apache-2.0"),
    ("restic-check", "Restic 备份状态（BSD-2 官方二进制钉版"
     "与 rclone 落选结论，只查状态不执行备份、不碰仓库）",
     "restic", "BSD-2-Clause"),
    ("polars-check", "Polars 数据状态（MIT 官方包钉版与"
     "可选 extra 结论，只查状态不跑查询、不读数据）",
     "polars", "MIT"),
    ("duckdb-check", "DuckDB 分析状态（MIT 用量账本只读聚合"
     "权威、analytics extra，只查状态不跑查询不落账）",
     "duckdb", "MIT"),
    ("voxcpm-check", "VoxCPM 语音状态（双轨裁定：日常 Kokoro、克隆/设计声音 VoxCPM，只查状态不合成）",
     "voxcpm", "Apache-2.0"),
    ("presidio-check", "Presidio 隐私状态（隔离运行裁定：版本兼容前不进正式包，只查状态）",
     "presidio-analyzer", "MIT"),
    ("opensandbox-check", "OpenSandbox 沙箱状态（本地隔离裁定，只查状态不执行命令）",
     "opensandbox", "Apache-2.0"),
    ("invokeai-check", "InvokeAI 图像状态（官方整套钉版，只查状态不生成）",
     "invokeai", "Apache-2.0"),
    ("activepieces-check", "Activepieces 自动化状态（CE 官方镜像钉版，只查状态不执行流程）",
     "activepieces", "MIT"),
    ("pi-check", "Pi 编码状态（官方整套钉版，审批+Space 之后，只查状态不执行）",
     "@earendil-works/pi-coding-agent", "MIT"),
    ("feishu-check", "飞书 CLI 状态（官方整套钉版，只查状态不连账号）",
     "@larksuite/cli", "MIT"),
    ("channels-check", "三渠道状态（Discord/Slack/Telegram 官方 SDK 钉版，只查状态不连账号）",
     "discord.py", "MIT"),
    ("hyperframes-check", "视频合成校验（粘贴 HyperFrames 合成 "
     "HTML，用上游校验器查 composition-id/时长/stage 齐不齐；"
     "填 status 查钉版，只校验不渲染不启动浏览器）",
     "@hyperframes/parsers", "Apache-2.0"),
    ("platform-dirs-check", "应用数据目录落点（粘贴应用名如 Jarvis，"
     "查这台机器上用户数据基目录与该应用数据目录落在哪，"
     "找数据/备份前先确认落点）",
     "platformdirs", "MIT"),
    ("instance-lock-check", "单实例锁自检（粘贴锁名如 jarvis，"
     "在临时目录真拿锁、验第二个实例被挡、再释放，"
     "防两个网关同时写坏同一份数据）",
     "portalocker", "BSD-3-Clause"),
    ("json-codec-check", "JSON 编解码自检（粘贴一段 JSON，"
     "用 Jarvis 唯一编解码出口解析再紧凑写回，验往返一致、"
     "看类型与字节数，落盘/发供应商前先验格式）",
     "pydantic-core", "MIT"),
    ("rate-limit-check", "限流模拟自检（填一个名字如 supplier-api，"
     "options 填 limit/window_seconds/hits，在独立计数器上真模拟"
     "几次调用看放行/拦截，不碰真实限流）",
     "limits", "MIT"),
    ("dot-path-check", "JSON 点号路径取值（粘贴供应商/买家 JSON，"
     "options path 填 items.0.price 这类点号路径，查值在不在、"
     "是多少；值是 null 与字段缺失分得清）",
     "jsonpointer", "BSD-3-Clause"),
    ("keyring-check", "系统钥匙串状态（填 status，查 OS 钥匙串后端"
     "能不能用，只查状态不读不回显任何密钥）",
     "keyring", "MIT"),
    ("circuit-breaker-check", "熔断模拟自检（填一个名字如 supplier-api，"
     "options 填 fail_max/failures，在独立熔断器上真模拟连续失败"
     "看何时跳闸拒绝，不碰真实熔断）",
     "pybreaker", "BSD-3-Clause"),
    ("lru-cache-check", "内存缓存淘汰模拟（粘贴逗号分隔的键序列，"
     "如 a,b,a,c，options capacity 填缓存能装几个，"
     "看命中/未命中/谁被淘汰；独立模拟不碰真实缓存）",
     "cachetools", "MIT"),
    ("ttl-cache-check", "TTL 缓存过期模拟（粘贴逗号分隔的键序列，"
     "如 supplier,price；options 填 ttl_seconds 存活秒数、"
     "advance_seconds 模拟快进秒数、max_entries 容量，"
     "看快进后谁还在、谁已过期；独立模拟不碰真实缓存）",
     "cachetools", "MIT"),
    ("trash-check", "回收站状态（填 status，查 OS 回收站后端装没装、"
     "版本多少，只查状态绝不移动或删除任何文件）",
     "send2trash", "BSD-3-Clause"),
    ("fulltext-check", "全文检索引擎状态（填 status，查 tantivy "
     "知识库检索能不能用，不可用时如实标 FTS5 降级，"
     "只查状态不读任何文档）",
     "tantivy", "MIT"),
    ("fake-data", "假测试数据生成（填种子数字，options 填 count/"
     "locale，生成假姓名/公司/邮箱/电话测 Bot 与流程，"
     "不碰真客户数据，同种子结果可复现）",
     "Faker", "MIT"),
    ("psutil-check", "主机指标采样状态（填 status，查 psutil "
     "主机/进程指标采样器装没装、版本多少，只查状态不采样"
     "CPU/内存、不读任何进程）",
     "psutil", "BSD-3-Clause"),
    ("latex-mathml", "LaTeX 公式转 MathML（粘贴 LaTeX 数学公式如 "
     "x^2 + \\frac{1}{2}，转成网页可渲染的 MathML，"
     "公式写错如实报错不猜）",
     "latex2mathml", "MIT"),
    ("qr-generate", "二维码生成（粘贴文字或链接如 WhatsApp 链接，"
     "options error 填 l/m/q/h 选纠错等级，生成 SVG 二维码，"
     "发买家/贴报价单用）",
     "segno", "BSD-3-Clause"),
    ("icalendar-check", "日历文件引擎状态（填 status，查 icalendar "
     ".ics 日历解析/序列化引擎装没装、版本多少，只查状态不读"
     "任何日历与日程）",
     "icalendar", "BSD-2-Clause"),
    ("html-to-markdown", "HTML 转 Markdown（粘贴网页 HTML 片段，"
     "如供应商页面复制的标题/列表/链接，转成 Markdown "
     "贴进文档或报价说明，脚本内容自动去掉）",
     "markdownify", "MIT"),
    ("cron-next", "定时表达式下次运行（输入 5 段 cron，options "
     "base 填起始时刻、count 填个数 1-10，算接下来几次几点跑）",
     "croniter", "MIT"),
    ("toml-edit", "TOML 配置保注释改值（粘贴 TOML 配置，"
     "options keys 填键路径、value 填新值，注释和顺序保留，"
     "改错如实报错不猜）",
     "tomlkit", "MIT"),
    ("mongo-uri-check", "MongoDB 连接串检查（粘贴 mongodb:// "
     "连接串，查主机/数据库/选项名对不对，只解析不连接，"
     "绝不回显账号密码）",
     "pymongo", "Apache-2.0"),
    ("postgres-dsn-check", "PostgreSQL 连接串检查（粘贴 "
     "postgresql:// 连接串，查主机/数据库/SSL 模式对不对，"
     "只解析不连接，绝不回显账号密码）",
     "asyncpg", "Apache-2.0"),
    ("chart-spec", "图表规格生成（粘贴 JSON 数据行数组，"
     "options x/y 填字段名、mark 填 bar/line/point/area，"
     "生成 Vega-Lite 图表规格贴报告页用）",
     "altair", "BSD-3-Clause"),
    ("amqp-url-check", "AMQP 连接串检查（粘贴 amqp:// 或 "
     "amqps:// 连接串，查主机/端口/虚拟主机/TLS 对不对，"
     "只解析不连接，绝不回显账号密码）",
     "pika", "BSD-3-Clause"),
    ("freefall-check", "桌面智能体状态（freefall 预置、只查状态"
     "不安装不运行不控桌面，6 条安全公告，运行须批准）",
     "freefall", "MIT"),
    ("openclaw-check", "整机助手状态（OpenClaw 预置、只查状态"
     "不安装不运行不起网关，整机对手只学设计抽零件，"
     "运行须批准）",
     "openclaw", "MIT"),
    ("hermes-check", "整机助手状态（Hermes 预置、只查状态"
     "不安装不运行不起网关，整机对手只学设计抽零件，"
     "运行须批准）",
     "hermes-agent", "MIT"),
    ("opencode-check", "整机助手状态（OpenCode 预置、只查状态"
     "不安装不运行不起服务，整机对手只学设计抽零件，"
     "运行须批准）",
     "opencode", "MIT"),
    ("orca-check", "整机助手状态（Orca 预置、只查状态"
     "不安装不运行不起舰队，整机对手只学设计抽零件，"
     "运行须批准）",
     "orca", "MIT"),
    ("deepseek-harness-check", "整机智能体状态（DeepSeek Harness 预置、"
     "只查状态不安装不运行不起运行时，整机对手只学设计抽零件，"
     "运行须批准）",
     "deepseek-harness", "MIT"),
    ("goose-check", "整机智能体状态（goose 预置、只查状态"
     "不安装不运行不起智能体，整机对手只学设计抽零件，"
     "运行须批准）",
     "goose", "Apache-2.0"),
    ("t3code-check", "整机智能体状态（T3 Code 预置、只查状态"
     "不安装不运行不起服务，整机对手只学设计抽零件，"
     "运行须批准）",
     "t3code", "MIT"),
    ("paperclip-check", "整机智能体状态（Paperclip 预置、只查状态"
     "不安装不运行不起服务，整机对手只学设计抽零件，"
     "运行须批准）",
     "paperclip", "MIT"),
    ("rakazo-check", "整机智能体状态（Rakazo 预置、只查状态"
     "不安装不运行不起机器人，整机对手只学设计抽零件，"
     "运行须批准）",
     "rakazo", "Apache-2.0"),
    ("ortools-check", "优化求解器状态（OR-Tools 预置、只查状态"
     "不安装不运行不求解，热门零件运行须批准）",
     "ortools", "Apache-2.0"),
    ("biome-check", "前端格式化检查状态（Biome 预置、只查状态"
     "不安装不运行不格式化，热门零件运行须批准）",
     "biome", "MIT OR Apache-2.0"),
    ("ty-check", "Python 类型检查状态（ty 预置、只查状态"
     "不安装不运行不查类型，热门零件运行须批准）",
     "ty", "MIT"),
    ("vllm-check", "本地模型服务状态（vLLM 预置、只查状态"
     "不安装不运行不服务模型，热门零件运行须批准）",
     "vllm", "Apache-2.0"),
    ("ollama-check", "本地模型运行状态（Ollama 预置、只查状态"
     "不安装不运行不拉模型，热门零件运行须批准）",
     "ollama", "MIT"),
    ("llama-cpp-check", "本地模型推理状态（llama.cpp 预置、只查状态"
     "不安装不运行不载模型，热门零件运行须批准）",
     "llama.cpp", "MIT"),
    ("comfyui-check", "生图生视频节点图状态（ComfyUI 预置、只查状态"
     "不安装不运行不生成，GPL 受限不拿代码，运行须批准）",
     "comfyui", "GPL-3.0"),
    ("agent-reach-check", "互联网之眼状态（Agent-Reach 预置、"
     "只查状态不安装不运行不读 cookie，热门零件运行须批准）",
     "agent-reach", "MIT"),
    ("horizon-check", "新闻雷达状态（Horizon 预置、"
     "只查状态不安装不运行不抓新闻不调模型，热门零件运行须批准）",
     "horizon", "MIT"),
    ("deno-check", "JS/TS 运行时状态（Deno 预置、"
     "只查状态不安装不运行不执行代码，热门零件运行须批准）",
     "deno", "MIT"),
    ("ruff-check", "Python 检查状态（Ruff 预置、"
     "只查状态不安装不运行不查不改文件，热门零件运行须批准）",
     "ruff", "MIT"),
    ("uv-check", "Python 包管理状态（uv 预置、"
     "只查状态不安装不运行不装包不同步，热门零件运行须批准）",
     "uv", "MIT OR Apache-2.0"),
    ("vite-check", "前端构建状态（vite 构建权威、"
     "只查状态不安装不运行不构建不预览，热门零件运行须批准）",
     "vite", "MIT"),
    ("oxc-check", "JS/TS 检查状态（oxc 预置、"
     "只查状态不安装不运行不查不改文件，热门零件运行须批准）",
     "oxc", "MIT"),
    ("esbuild-check", "JS/TS 打包状态（esbuild 预置、"
     "只查状态不安装不运行不打包不压缩文件，热门零件运行须批准）",
     "esbuild", "MIT"),
    ("rolldown-check", "JS/TS 打包状态（rolldown 预置、"
     "只查状态不安装不运行不打包文件，热门零件运行须批准）",
     "rolldown", "MIT"),
    ("three-check", "3D 引擎状态（three.js 唯一 3D 引擎权威、"
     "懒 chunk 钉版 r188，只查状态不安装不运行不渲染，"
     "热门零件运行须批准）",
     "three", "MIT"),
    ("r3f-check", "3D 声明式渲染状态（React Three Fiber 预置、"
     "three 之上渲染层不作第二场景权威，只查状态不安装"
     "不运行不渲染，热门零件运行须批准）",
     "@react-three/fiber", "MIT"),
    ("openmausbot-check", "整机智能体状态（OpenMausBot 预置、"
     "只查状态不安装不运行不起机器人/虚拟机，整机对手只学"
     "设计抽零件，运行须批准）",
     "openmausbot", "Apache-2.0"),
    ("kafka-bootstrap-check", "Kafka 代理地址检查（粘贴 "
     "host:port,host:port 代理列表，查每个代理主机/端口/"
     "地址族对不对，只解析不连接）",
     "kafka-python", "Apache-2.0"),
    ("nats-url-check", "NATS 服务器地址检查（粘贴 "
     "nats://host:4222,tls://host:4222 地址列表，查每个"
     "服务器协议/主机/端口/TLS 对不对，只解析不连接，"
     "绝不回显账号密码）",
     "nats-py", "Apache-2.0"),
    ("faststream-spec-check", "FastStream 消息规格检查（粘贴 "
     "NATS subject 列表，逗号或换行分隔，用上游框架生成 "
     "AsyncAPI 规格查通道/操作个数，只生成不连接）",
     "faststream", "Apache-2.0"),
    ("minio-endpoint-check", "MinIO/S3 端点检查（粘贴 "
     "https://host:9000/bucket 端点列表，逗号或换行分隔，"
     "查主机/端口/加密/桶名对不对，只校验不连接，"
     "绝不回显账号密码）",
     "minio", "Apache-2.0"),
    ("diff-summary", "补丁变更摘要（粘贴 .patch/.diff 内容，"
     "查改了哪些文件、增删多少行，只回路径与计数不回正文，"
     "审供应商/外包交付的补丁用）",
     "unidiff", "MIT"),
    ("feed-parse", "订阅源解析（粘贴 RSS/Atom XML 内容，"
     "查源标题与每条的标题/链接/发布时间，只解析粘贴内容"
     "绝不联网抓取，核供应商/博客订阅源用）",
     "feedparser", "BSD-2-Clause"),
    ("hosts-check", "hosts 文件检查（粘贴 hosts 文本，查每行"
     "地址与主机名对不对，只解析绝不写系统 hosts，"
     "注释不回显）",
     "python-hosts", "MIT"),
    ("json-schema", "JSON 结构校验（粘贴 JSON 内容，"
     "options schema 填 JSON Schema，查字段齐不齐、"
     "类型对不对，只校验绝不联网取 schema，"
     "核供应商/API 返回结构用）",
     "jsonschema", "MIT"),
    ("bib-check", "BibTeX 文献条目检查（粘贴 .bib 内容，查每条"
     "引用键/类型/标题/年份，只回字段名，作者与 DOI 不回显）",
     "bibtexparser", "MIT"),
    ("ipynb-check", "Jupyter 笔记本检查（粘贴 .ipynb 内容，查"
     "单元格/输出个数与内核信息，只回计数，代码与输出不回显）",
     "nbformat", "BSD-3-Clause"),
    ("ris-check", "RIS 文献条目检查（粘贴 .ris 内容，查每条"
     "类型/标题/年份，只回字段名，作者与 DOI 不回显）",
     "rispy", "MIT"),
    ("enw-check", "EndNote 文献条目检查（粘贴 .enw 内容，查每条"
     "类型/标题/年份，只回字段标签，作者与 DOI 不回显）",
     "bibliography-io", "MIT"),
    ("ged-check", "GEDCOM 家谱文件检查（粘贴 .ged 内容，查个人/"
     "家庭/来源个数，只回计数，姓名与日期不回显）",
     "gedcom7", "MIT"),
    ("geojson-check", "GeoJSON 地图数据检查（粘贴 GeoJSON 内容，"
     "查要素/几何个数与类型，只回计数，坐标与属性值不回显）",
     "geojson", "BSD-3-Clause"),
    ("vcard-check", "vCard 名片检查（粘贴 .vcf 内容，查名片张数"
     "与字段名/计数，只回字段名，姓名邮箱电话不回显）",
     "vobject", "Apache-2.0"),
    ("org-check", "Org 笔记检查（粘贴 .org 内容，查标题/TODO/"
     "排期个数，只回计数，标题标签日期不回显）",
     "orgparse", "BSD-2-Clause"),
    ("nbib-check", "PubMed 文献条目检查（粘贴 .nbib 内容，查条目/"
     "期刊/综述个数，只回计数，作者与 PMID/DOI 不回显）",
     "biopython", "Biopython License Agreement"),
    ("mediawiki-check", "MediaWiki 维基文本检查（粘贴 .mediawiki "
     "内容，查标题/链接/模板个数，只回计数，标题链接不回显）",
     "mwparserfromhell", "MIT"),
    ("gpx-check", "GPX 轨迹检查（粘贴 .gpx 内容，查航点/轨迹点/"
     "路线点个数，只回计数，名称与坐标不回显）",
     "lxml", "BSD-3-Clause"),
    ("kml-check", "KML 地图标记检查（粘贴 .kml 内容，查标记/"
     "文件夹/坐标个数，只回计数，名称与坐标不回显）",
     "lxml", "BSD-3-Clause"),
    ("gemtext-check", "Gemtext 胶囊文本检查（粘贴 .gmi 内容，"
     "查标题/链接/列表/引用个数，只回计数，标题链接不回显）",
     "gemtext", "MIT"),
    ("fountain-check", "Fountain 剧本检查（粘贴 .fountain 内容，"
     "查场景/角色/对白个数，只回计数，标题对白不回显）",
     "fountain-parser", "MIT"),
    ("opml-check", "OPML 订阅清单检查（粘贴 .opml 内容，查大纲/"
     "订阅源/文件夹个数，只回计数，标题与网址不回显）",
     "lxml", "BSD-3-Clause"),
    ("tcx-check", "TCX 运动记录检查（粘贴 .tcx 内容，查活动/圈/"
     "轨迹点个数，只回计数，心率坐标时间不回显）",
     "lxml", "BSD-3-Clause"),
    ("osm-check", "OSM 地图数据检查（粘贴 .osm 内容，查节点/路/"
     "关系个数，只回计数，坐标与标签值不回显）",
     "lxml", "BSD-3-Clause"),
    ("textile-check", "Textile 标记检查（粘贴 .textile 内容，查标题/"
     "段落/列表/表格/链接个数，只回计数，标题正文不回显）",
     "textile", "BSD-3-Clause"),
    ("musicxml-check", "MusicXML 乐谱检查（粘贴 .musicxml 内容，"
     "查声部/小节/音符个数，只回计数，标题歌词不回显）",
     "lxml", "BSD-3-Clause"),
    ("creole-check", "WikiCreole 标记检查（粘贴 .creole 内容，"
     "查标题/列表/表格/链接个数，只回计数，标题正文不回显）",
     "creoleparser", "MIT"),
    ("tex-check", "LaTeX 文档检查（粘贴 .tex 内容，"
     "查章节/图表/公式/引用个数，只回计数，标题正文不回显）",
     "pylatexenc", "MIT"),
    ("svg-check", "SVG 图形检查（粘贴 .svg 内容，查形状/文字/"
     "图片/链接个数，只回计数，标题文字链接不回显）",
     "svgelements", "MIT"),
    ("adoc-check", "AsciiDoc 文档检查（粘贴 .adoc 内容，"
     "查标题/章节/列表/表格/链接个数，只回计数，标题正文不回显）",
     "all2md", "MIT"),
    ("rst-check", "reStructuredText 文档检查（粘贴 .rst 内容，"
     "查标题/章节/指令/列表/表格/链接个数，只回计数，标题正文不回显）",
     "docutils", "public domain / BSD-0-Clause"),
    ("pod-check", "Perl POD 文档检查（粘贴 .pod 内容，"
     "查标题/列表/链接个数，只回计数，标题正文不回显）",
     "tree-sitter-pod", "Artistic-2.0"),
    ("markdown-check", "Markdown 文档检查（粘贴 .md 内容，"
     "查标题/章节/列表/表格/代码/链接个数，只回计数，标题正文不回显）",
     "markdown-it-py", "MIT"),
]


# Panel entry contract (wiring114, repay item 3 with line2): every tool
# carries a Chinese placeholder plus a runnable example (text+options)
# the generic panel can prefill, so Hughes sees what to type instead of
# guessing formats. Guard test_text_tool_entry_examples runs every
# example through its endpoint (named lib skip when absent locally;
# full-deps CI must run all). frontend_connected mirrors api_connected per tool (panel landed
# b358; real backend cutover still owed, never fake-connected).
_EXAMPLES: Dict[str, Any] = {
    "language-detect": ("输入一段文字", "This is a simple English sentence.", {}),
    "emoji-list": ("输入带 Emoji 的文字", "hello \U0001F600", {}),
    "kana-convert": ("输入日文假名", "\u3053\u3093\u306b\u3061\u306f", {}),
    "cron-describe": ("输入 cron 表达式，如 0 9 * * 1", "0 9 * * 1", {}),
    "grapheme-split": ("输入要切分的文字", "hello", {}),
    "code-highlight": ("输入代码", "print('hi')", {}),
    "css-parse": ("输入 CSS 样式", "body { color: red; }", {}),
    "slug-text": ("输入标题文字", "Hello World", {}),
    "pinyin-convert": ("输入中文", "\u4f60\u597d", {}),
    "fuzzy-match": ("输入要匹配的文字", "hello",
                    {"choices": ["hallo", "world"]}),
    "text-repair": ("输入乱码文字", "hello", {}),
    "english-inflect": ("输入英文单词", "cat", {}),
    "phonetic-code": ("输入英文名", "Smith", {}),
    "natural-sort": ("每行一个名字", "file10\nfile2", {}),
    "safe-filename": ("输入文件名", "a/b:c.txt", {}),
    "duration-parse": ("输入时长，如 1h30m", "1h30m", {}),
    "human-format": ("输入字节数", "1536", {}),
    "keyword-extract": ("输入正文", "Jarvis is great",
                        {"keywords": ["Jarvis"]}),
    "template-extract": ("输入符合模板的文字", "name=King",
                         {"template": "name={name}"}),
    "json-query": ("输入 JSON", '{"a": {"b": 1}}',
                   {"expression": "a.b"}),
    "domain-split": ("输入域名", "www.example.co.uk", {}),
    "base58-codec": ("输入要编码的文字", "hello", {}),
    "language-tag": ("输入语言标签，如 zh-cn", "zh-cn", {}),
    "sql-summary": ("输入 SQL", "SELECT id FROM users", {}),
    "hijri-calendar": ("输入日期 YYYY-MM-DD", "2026-12-30", {}),
    "css-color": ("输入颜色名或十六进制", "red", {}),
    "geo-distance": ("输入起点纬度,经度", "39.9,116.4",
                     {"other": "31.2,121.5"}),
    "utm-convert": ("输入纬度,经度", "39.9,116.4", {}),
    "sun-times": ("输入纬度,经度", "39.9,116.4",
                  {"date": "2026-12-30", "timezone": "Asia/Shanghai"}),
    "holiday-calendar": ("输入日期 YYYY-MM-DD", "2026-01-01",
                         {"country": "CN"}),
    "locale-format": ("输入日期 YYYY-MM-DD", "2026-12-30", {}),
    "word-stem": ("输入英文词", "running cats", {}),
    "unit-convert": ("输入数值", "100",
                     {"from": "centimeter", "to": "meter"}),
    "data-diff": ("输入 JSON", '{"a": 1}', {"other": {"a": 2}}),
    "phone-parse": ("输入带国家码的电话号码", "+852 9871 8421", {}),
    "yaml-edit": ("输入 YAML 配置（注释会保留）", "# 名字\nname: old\n",
                  {"keys": ["name"], "value": "new"}),
    "zh-segment": ("输入中文句子", "智能员工平台帮助 Hughes 干活", {}),
    "display-width": ("输入要量宽度的文字", "中文a", {}),
    "barcode-generate": ("输入条码内容", "Jarvis-123",
                         {"format": "code128"}),
    "ordered-unique": ("每行一项，重复行只留第一次出现", "b\na\nb\nc\na", {}),
    "jsonl-codec": ("每行一条 JSON，如 {\"a\": 1}", '{"a": 1}\n{"b": 2}', {}),
    "frozen-mapping": ("输入 JSON 对象，值只能是文字/数字/布尔/null",
                       '{"name": "jarvis", "count": 3}', {}),
    "dead-code-scan": ("粘贴 Python 代码，找出没人用的函数/变量",
                       "def used():\n    return 1\n\ndef unused_xyz():\n    return 2\n\nprint(used())\n", {}),
    "file-type-sniff": ("粘贴文件内容的 base64，按魔数识别真实类型",
                        "iVBORw0KGgoAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA==", {}),
    "graph-path": ("每行一条边：起点 终点 权重（权重可省）",
                   "A B 1\nB D 1\nA C 5\nC D 5\n",
                   {"source": "A", "target": "D"}),
    "cbor-codec": ("粘贴 JSON 转 CBOR base64；options mode=decode 反转",
                   '{"name": "jarvis", "n": 3}', {}),
    "code-complexity": ("粘贴 Python 代码，看每个函数分支复杂度与等级",
                        "def check(x):\n    if x > 0:\n        return 1\n"
                        "    elif x < 0:\n        return -1\n    return 0\n",
                        {}),
    "json-patch": ("粘贴源 JSON，options target 生成补丁；options patch 应用补丁",
                   '{"name": "jarvis", "count": 3}',
                   {"target": {"name": "jarvis", "count": 4}}),
    "grammar-parse": ("粘贴要解析的文字，options grammar 写 EBNF 语法",
                      "1 + 2 - 3",
                      {"grammar": "start: expr\n?expr: term ((\"+\"|\"-\") term)*\n"
                                  "?term: NUMBER\n%import common.NUMBER\n"
                                  "%import common.WS\n%ignore WS\n"}),
    "brotli-codec": ("粘贴文字压缩成 Brotli base64；options mode=decode 反转",
                     "贾维斯 brotli 入口 " * 5, {}),
    "semver-compare": ("输入严格 SemVer，如 2.0.0；options other 填另一个版本比新旧",
                       "2.0.0", {"other": "1.9.9"}),
    "interval-overlap": ("每行一段：起 止 名称，如 9 11 会议；options point 查某时刻撞了哪几段",
                         "9 11 会议\n10 12 专注\n13 14 午饭", {"point": 10.5}),
    "sql-transpile": ("粘贴一条 SQL，options read/write 选方言（默认 mysql 转 postgres）",
                      "SELECT `id`, `name` FROM `users` LIMIT 10",
                      {"read": "mysql", "write": "postgres"}),
    "brace-expand": ("粘贴一个花括号式，如 photos/{cat,dog}-{1..3}.jpg，展开成全部文件名",
                     "photos/{cat,dog}-{1..3}.jpg", {}),
    "short-id": ("输入非负整数（逗号或空格分隔）生成短 ID；options mode=decode 把短 ID 还原成数字",
                 "1, 2, 3", {}),
    "poly-solve": ("输入多项式系数（最高次在前，逗号或空格分隔，如 1, 0, -4 表示 x²-4）",
                   "1, 0, -4", {}),
    "msgpack-codec": ("粘贴 JSON 转 MessagePack base64；options mode=decode 反转",
                      '{"name": "jarvis", "n": 3}', {}),
    "chinese-numerals": ("输入数字转中文；options mode=rmb 人民币大写、"
                         "mode=parse 中文转数字", "1234567", {}),
    "chinese-script": ("粘贴简体转繁体；options direction=t2s 繁转简、"
                       "direction=s2twp 台湾用词", "简体中文软件", {}),
    "zstd-codec": ("粘贴文字压缩成 Zstandard base64；options mode=decode 反转",
                   "贾维斯 zstd 入口 " * 5, {}),
    "plus-code": ("输入纬度,经度，如 22.5431,114.0577；options mode=decode 反转",
                  "22.5431,114.0577", {}),
    "lunar-calendar": ("输入公历日期，如 1996-06-11 转农历；"
                       "options mode=lunar 农历转公历、leap=true 闰月",
                       "1996-06-11", {}),
    "lz4-codec": ("粘贴文字压缩成 LZ4 base64；options mode=decode 反转",
                  "贾维斯 lz4 入口 " * 5, {}),
    "cjk-spacing": ("粘贴中英混排文字，自动在中文与英文/数字之间加空格",
                    "贾维斯Jarvis2026年真好用", {}),
    "snappy-codec": ("粘贴文字压缩成 Snappy base64；options mode=decode 反转",
                     "贾维斯 snappy 入口 " * 5, {}),
    "china-id-check": ("粘贴 15/18 位身份证号码校验真伪与地区生日性别，"
                       "结果不回显完整号码", "11010519491231002X", {}),
    "dns-name": ("粘贴 DNS 域名规范化；options record_type 填 MX/A/AAAA "
                 "查编号，record_code 填编号查类型（离线不联网）",
                 "Mail.Example.COM", {"record_type": "MX"}),
    "china-workday": ("输入日期 YYYY-MM-DD，查是不是中国法定工作日、"
                      "节假日还是调休上班",
                      "2026-02-14", {}),
    "idna-host": ("粘贴主机名/国际域名，转 ASCII punycode 形式，"
                  "并查假 xn-- 标签与不可见字符第二拼写",
                  "例子.测试", {}),
    "rtf-to-text": ("粘贴 RTF 文档（Word/TextEdit 富文本源码），"
                    "转成纯文本",
                    r"{\rtf1\ansi Hello \b World\b0\par Second line}",
                    {}),
    "json5-parse": ("粘贴 JSON5 配置（可带注释、单引号、尾逗号，"
                    "如 VSCode/tsconfig 配置），转成标准 JSON",
                    "{name: 'Jarvis', // comment\n"
                    " ports: [8080, 9090,], debug: true}", {}),
    "html-sanitize": ("粘贴 HTML，去掉脚本、点击事件等危险内容；"
                      "options mode=text 转纯文本、mode=escape 转义",
                      '<p onclick="evil()">你好 <b>Jarvis</b></p>'
                      "<script>alert(1)</script>", {}),
    "price-extract": ("粘贴供应商报价文字，抽出金额与币种",
                      "Supplier quote: US$7.19 / pc EXW, MOQ 500", {}),
    "natural-date": ("输入自然日期，如 明天、3 days ago、2026年12月31日；"
                     "options base 可填基准时刻 ISO（默认现在）",
                     "明天", {"base": "2026-12-30T09:00:00"}),
    "sortable-id": ("输入 Unix 时间戳秒数生成 ULID，或填 now 生成当前；"
                    "options mode=decode 把 ULID 解回嵌入时间",
                    "1798651385", {}),
    "fast-fingerprint": ("粘贴要算指纹的文字，生成 XXH3-64/128 内容指纹"
                         "（去重/缓存键用，不是安全哈希）；"
                         "options seed 可填整数种子（默认 0）",
                         "hello Jarvis", {}),
    "payment-check": ("粘贴 IBAN 或银行卡号校验是否有效"
                      "（只回有效/无效，不回号码本身）；"
                      "options mode 可填 iban 或 card（默认自动识别）",
                      "DE89 3704 0044 0532 0130 00", {}),
    "safe-calc": ("输入算式，如 7.19 * 500 + 98（只算加减乘除、"
                  "括号和幂，不执行代码）",
                  "7.19 * 500 + 98", {}),
    "sorted-list": ("每行一项粘贴清单；options mode=numeric 按数字排"
                    "（默认按文字排）",
                    "banana\napple\ncherry", {}),
    "nested-extract": ("粘贴 JSON；options path 填抽取路径，如 "
                       "items.*.price（* 表示列表每一项）",
                       '{"items": [{"price": 7.19}, {"price": 8.5}]}',
                       {"path": "items.*.price"}),
    "url-check": ("粘贴完整网址，如 https://www.example.com/path?q=1，"
                  "校验并拆出域名/端口/路径",
                  "https://www.example.com/path?q=1", {}),
    "currency-convert": ("输入金额；options from/to 填币种代码、date 填"
                         "汇率日期（必填，欧洲央行历史汇率，数据至"
                         "2026-11-23，不冒充实时汇率）",
                         "100", {"from": "USD", "to": "CNY",
                                 "date": "2026-11-20"}),
    "template-render": ("粘贴模板文字，占位写 {{ name }}；"
                        "options context 填占位的值，如报价信填客户名/数量",
                        "Dear {{ name }}, your order of {{ qty }} pcs "
                        "is ready.",
                        {"context": {"name": "King", "qty": 500}}),
    "xml-check": ("粘贴完整 XML，如订单/发票报文；硬化解析，"
                  "带 DOCTYPE/实体的会被拒",
                  '<order id="A1"><item>Widget</item>'
                  "<qty>500</qty></order>", {}),
    "env-check": ("粘贴 .env 配置文本；只列键名，值不回显",
                  "API_KEY=xxxx\nHOST=example.com", {}),
    "header-check": ("粘贴 HTTP 头，每行 名: 值；只列头名与重复/冲突，"
                     "值不回显",
                     "Host: example.com\nAccept: text/html", {}),
    "pe-check": ("粘贴 .exe/.dll 文件的 base64；只查不执行",
                 "TVoAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABQRQAAZIYBAICFdGcAAAAA"
                 "AAAAAPAAIgALAgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAudGV4dAAAAAABAAAAEAAAAAIAAAACAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=", {}),
    "sandbox-check": ("输入 status 查云沙箱配置状态", "status", {}),
    "langfuse-check": ("输入 status 查 Langfuse 配置状态", "status", {}),
    "langgraph-check": ("输入 status 查 LangGraph 钉版与分工结论", "status", {}),
    "temporal-check": ("输入 status 查 Temporal 钉版与分工结论", "status", {}),
    "pipecat-check": ("输入 status 查 Pipecat 钉版与分工结论", "status", {}),
    "livekit-agents-check": ("输入 status 查 LiveKit Agents 钉版与分工结论", "status", {}),
    "sherpa-check": ("输入 status 查语音引擎状态", "status", {}),
    "garak-check": ("输入 status 查红队扫描状态", "status", {}),
    "whisper-cpp-check": ("输入 status 查 whisper.cpp 后路状态", "status", {}),
    "opik-check": ("输入 status 查 Opik 本地评估指标权威状态", "status", {}),
    "tauri-check": ("输入 status 查 Tauri 桌面壳预置状态", "status", {}),
    "netbird-check": ("输入 status 查 NetBird 组网客户端预置状态", "status", {}),
    "gws-check": ("输入 status 查 gws 连接应用预置状态", "status", {}),
    "spec-kit-check": ("输入 status 查 spec-kit 规格脚手架预置状态", "status", {}),
    "msgspec-check": ("输入 status 查 msgspec 序列化预置状态", "status", {}),
    "aiofiles-check": ("输入 status 查 aiofiles 异步文件预置状态", "status", {}),
    "a2ui-check": ("输入 status 查 a2ui 界面协议预置状态", "status", {}),
    "ag-ui-check": ("输入 status 查 ag-ui 事件协议预置状态", "status", {}),
    "assistant-ui-check": ("输入 status 查 assistant-ui 聊天原语预置状态", "status", {}),
    "anarlog-check": ("输入 status 查 anarlog 会议笔记预置状态", "status", {}),
    "astryx-check": ("输入 status 查 astryx 设计系统预置状态", "status", {}),
    "caddy-check": ("输入 status 查 caddy HTTPS 服务器预置状态", "status", {}),
    "caveman-check": ("输入 status 查 caveman 上下文压缩预置状态", "status", {}),
    "conductor-check": ("输入 status 查 conductor 持久工作流预置状态", "status", {}),
    "excalidraw-check": ("输入 status 查 excalidraw 白板预置状态", "status", {}),
    "geopy-check": ("输入 status 查 geopy 地理编码预置状态", "status", {}),
    "google-skills-check": ("输入 status 查 google/skills 谷歌技能集预置状态", "status", {}),
    "home-assistant-check": ("输入 status 查 home-assistant 家居平台预置状态", "status", {}),
    "last30days-check": ("输入 status 查 last30days 近30天研究预置状态", "status", {}),
    "leaflet-check": ("输入 status 查 leaflet 地图预置状态", "status", {}),
    "loguru-check": ("输入 status 查 loguru 日志预置状态", "status", {}),
    "mermaid-check": ("输入 status 查 mermaid 图示预置状态", "status", {}),
    "miniskydive-check": ("输入 status 查 miniskydive 桌面代理预置状态", "status", {}),
    "obsidian-skills-check": ("输入 status 查 obsidian-skills 笔记技能预置状态", "status", {}),
    "open-code-review-check": ("输入 status 查 open-code-review 代码审查预置状态", "status", {}),
    "pansalegrand-check": ("输入 status 查 pansalegrand 桌面副驾预置状态", "status", {}),
    "pendulum-check": ("输入 status 查 pendulum 日期时间预置状态", "status", {}),
    "pyinstrument-check": ("输入 status 查 pyinstrument 性能剖析预置状态", "status", {}),
    "textual-check": ("输入 status 查 textual 终端界面预置状态", "status", {}),
    "watchdog-check": ("输入 status 查 watchdog 文件监视预置状态", "status", {}),
    "xmltodict-check": ("输入 status 查 xmltodict XML字典预置状态", "status", {}),
    "stitch-skills-check": ("输入 status 查 stitch-skills 设计技能预置状态", "status", {}),
    "security-audit-skill-check": ("输入 status 查 security-audit-skill 安全审计技能预置状态", "status", {}),
    "uptime-kuma-check": ("输入 status 查 uptime-kuma 可用性监控预置状态", "status", {}),
    "utm-check": ("输入 status 查 utm UTM 坐标库状态", "status", {}),
    "webcolors-check": ("输入 status 查 webcolors CSS 颜色库状态", "status", {}),
    "livekit-check": ("输入 status 查 LiveKit 房间 SDK 状态", "status", {}),
    "promptfoo-check": ("输入 run 真跑确定性评测套件（无模型）；"
                        "输入 status 查状态", "run", {}),
    "context7-check": ("输入 probe 本机真启 Context7 官方 MCP "
                       "查工具表（无密钥不查文档）；输入 status 查状态",
                       "probe", {}),
    "graphiti-check": (
        "输入 run 隔离临时图真跑存/查/隔离/失效"
        "（不联网不用模型）；输入 status 查状态", "run", {}),
    "hindsight-check": ("输入 probe 只查自配服务器版本（不读不写"
                        "记忆）；输入 status 查状态", "status", {}),
    "scrapling-check": ("输入 status 查 Scrapling 抓取预置状态", "status", {}),
    "qdrant-check": ("输入 status 查 Qdrant 向量检索状态", "status", {}),
    "paddleocr-check": ("输入 status 查 PaddleOCR OCR 预置状态", "status", {}),
    "funasr-check": ("输入 status 查 FunASR 语音识别预置状态", "status", {}),
    "lightrag-check": ("输入 status 查 LightRAG 图谱检索预置状态", "status", {}),
    "litellm-check": ("输入 status 查 LiteLLM 模型网关预置状态", "status", {}),
    "ragflow-check": ("输入 status 查 RAGFlow 文档检索预置状态", "status", {}),
    "browser-use-check": ("输入 status 查 Browser Use 浏览器智能体预置状态", "status", {}),
    "rea-check": ("输入 status 查 REA 逆向分析预置状态", "status", {}),
    "docling-doc": ("粘贴 DoclingDocument JSON 全文", '{"schema_name": "DoclingDocument", "version": "1.13.0", "name": "t", "origin": null, "furniture": {"self_ref": "#/furniture", "parent": null, "children": [], "content_layer": "furniture", "name": "_root_", "label": "unspecified"}, "body": {"self_ref": "#/body", "parent": null, "children": [{"cref": "#/texts/0"}], "content_layer": "body", "name": "_root_", "label": "unspecified"}, "groups": [], "texts": [{"self_ref": "#/texts/0", "parent": {"cref": "#/body"}, "children": [], "content_layer": "body", "label": "text", "prov": [], "orig": "hello jarvis", "text": "hello jarvis"}], "pictures": [], "tables": [], "key_value_items": [], "form_items": [], "pages": {}}', {}),
    "html-date": ("粘贴网页 HTML 全文；只抽发布日期，不抓取网址",
                  '<html><head><meta property="article:published_time" '
                  'content="2026-12-01T10:00:00+08:00"></head>'
                  "<body>news</body></html>", {}),
    "font-check": ("粘贴字体文件（.ttf/.otf/.woff）的 base64；只查不安装",
                   "AAEAAAAKAIAAAwAgT1MvMmjIYlEAAAFoAAAAYGNtYXAAEQVWAAAByAAAADBnbHlm"
                   "FlGcGQAAAKwAAAAwaGVhZBMZkjsAAAEEAAAANmhoZWEHdQI8AAABRAAAACRobXR4"
                   "BE0AlAAAATwAAAAIbG9jYQAYAAAAAAD8AAAABm1heHAABgAkAAAA3AAAACBuYW1l"
                   "IPA6bwAAAfgAAAGecG9zdP+fADIAAAOYAAAAIAACAGIAAAIyAsoABgAJAAAzETMB"
                   "FSERESEBYloBdv6KAQb++gLK/o5M/vQBWAEDAAABAAAAAgAjAAMAAAAAAAEAAAAA"
                   "AAAAAAAAAAAAAAAAAAAAAAAYAAAAAQAAAAIAACgw9D1fDzz1AAMD6AAAAADUr7rS"
                   "AAAAANwLk70ABf/wA0EC2QAAAAYAAgAAAAAAAAH0ADICWQBiAAEAAAQt/tsAAANZ"
                   "AAUABQNBAAEAAAAAAAAAAAAAAAAAAAACAAQCVAGQAAUAAAKKAlgAAABLAooCWAAA"
                   "AV4AMgFCAAACCwUCBAUEAgIEAAAAAAIAAAAAAAAAAgAAAEdPT0cBQP////8ELf7b"
                   "AAAELQElAAAAAQAAAAACGALKAAAAIAAAAAAAAgAAAAQAAAAUAAMACgAAABQADAAA"
                   "AAAAHAAAAAAAAAABAAECgAABAoAAAAABAAAABwBaAAMAAQQJAAAAXgAAAAMAAQQJ"
                   "AAEAIABeAAMAAQQJAAIADgB+AAMAAQQJAAMAQgCMAAMAAQQJAAQAMADOAAMAAQQJ"
                   "AAUAGgD+AAMAAQQJAAYALAEYAEMAbwBwAHkAcgBpAGcAaAB0ACAAMgAwADEANwAg"
                   "AEcAbwBvAGcAbABlACAASQBuAGMALgAgAEEAbABsACAAUgBpAGcAaAB0AHMAIABS"
                   "AGUAcwBlAHIAdgBlAGQALgBOAG8AdABvACAAUwBhAG4AcwAgAEwAeQBjAGkAYQBu"
                   "AFIAZQBnAHUAbABhAHIAMgAuADAAMAAwADsARwBPAE8ARwA7AE4AbwB0AG8AUwBh"
                   "AG4AcwBMAHkAYwBpAGEAbgAtAFIAZQBnAHUAbABhAHIATgBvAHQAbwAgAFMAYQBu"
                   "AHMAIABMAHkAYwBpAGEAbgAgAFIAZQBnAHUAbABhAHIAVgBlAHIAcwBpAG8AbgAg"
                   "ADIALgAwADAAMABOAG8AdABvAFMAYQBuAHMATAB5AGMAaQBhAG4ALQBSAGUAZwB1"
                   "AGwAYQByAAAAAwAAAAAAAP+cADIAAAAAAAAAAAAAAAAAAAAAAAAAAA==", {}),
    "distro-check": ("粘贴 /etc/os-release 全文；只识别不执行",
                     'NAME="Ubuntu"\nVERSION_ID="24.04"\nID=ubuntu\n'
                     "ID_LIKE=debian\nVERSION_CODENAME=noble", {}),
    "tz-lookup": ("输入纬度, 经度，如北京 39.9042, 116.4074",
                  "39.9042, 116.4074", {}),
    "html-select": ("粘贴网页 HTML；options selector 填 CSS"
                    "选择器如 .price::text，或 XPath 如 //a/@href",
                    '<div class="price">US$7.50</div>',
                    {"selector": ".price::text"}),
    "audio-tag-check": ("粘贴音频文件的 base64；只查不播放",
                        "UklGRsQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YaAAAAAAAAAA"
                        "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                        "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                        "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
                        "AAAAAAAAAAAAAAAA",
                        {}),
    "email-check": ("粘贴买家邮箱，如 info@liuhaoglobal.com",
                    "info@liuhaoglobal.com", {}),
    "five-pages-check": ("不用填，点运行看五页热门逐家装没装", "status", {}),
    "doc-to-markdown": ("粘贴文档文件的 base64；options format 填"
                        " pdf/docx/pptx/html/csv/json/xml/txt",
                        "PGgxPlF1b3RlPC9oMT48cD41MDAgcGNzPC9wPg==",
                        {"format": "html"}),
    "cosine-similarity": ("两行各贴一个向量，如第一行 1, 0 第二行 1, 1",
                          "1, 0\n1, 1", {}),
    "disk-cache-check": ("粘贴 JSON 对象；临时缓存往返校验，不留数据",
                         '{"supplier": "ABC", "price": 7.5, "qty": 500}', {}),
    "path-glob-check": (
        '粘贴 JSON，如 {"path": "data/state.db", '
        '"patterns": ["data/**", "*.pem"]}',
        '{"path": "data/state.db", "patterns": ["data/**", "*.pem"]}',
        {}),
    "oid-check": ("粘贴 OID，如 1.2.840.113549.1.1.11",
                  "1.2.840.113549.1.1.11", {}),
    "http-response-check": (
        "粘贴原始 HTTP/1.1 响应全文；只回状态码/头名/正文字节数",
        "HTTP/1.1 200 OK\nContent-Type: text/plain\n"
        "Content-Length: 5\n\nhello", {}),
    "cdp-method-check": ("填 CDP 方法名，如 Page.navigate",
                         "Page.navigate", {}),
    "cua-check": ("输入 status 查 Cua 钉版与遥测硬关开关", "status", {}),
    "chrome-devtools-check": ("输入 status 查 Chrome 调试钉版与硬化开关", "status", {}),
    "github-mcp-check": ("输入 status 查 GitHub MCP 钉版与只读开关", "status", {}),
    "keycloak-check": ("输入 status 查 Keycloak 钉版与选一结论", "status", {}),
    "infisical-check": ("输入 status 查 Infisical 钉版与 ee 关闭结论", "status", {}),
    "ntfy-check": ("输入 status 查 ntfy 钉版与双许可结论", "status", {}),
    "valkey-check": ("输入 status 查 Valkey 钉版与 AGPL 裁定结论", "status", {}),
    "gitleaks-check": ("输入 status 查 Gitleaks 钉版与硬门结论", "status", {}),
    "trivy-check": ("输入 status 查 Trivy 钉版与硬门结论", "status", {}),
    "restic-check": ("输入 status 查 Restic 钉版与 rclone 落选结论", "status", {}),
    "polars-check": ("输入 status 查 Polars 钉版与 extra 结论", "status", {}),
    "duckdb-check": ("输入 status 查 DuckDB 分析引擎状态", "status", {}),
    "voxcpm-check": ("输入 status 查voxcpm-check状态与裁定", "status", {}),
    "presidio-check": ("输入 status 查presidio-check状态与裁定", "status", {}),
    "opensandbox-check": ("输入 status 查opensandbox-check状态与裁定", "status", {}),
    "invokeai-check": ("输入 status 查invokeai-check状态与裁定", "status", {}),
    "activepieces-check": ("输入 status 查activepieces-check状态与裁定", "status", {}),
    "pi-check": ("输入 status 查pi-check状态与裁定", "status", {}),
    "feishu-check": ("输入 status 查feishu-check状态与裁定", "status", {}),
    "channels-check": ("输入 status 查channels-check状态与裁定", "status", {}),
    "hyperframes-check": (
        "粘贴 HyperFrames 合成 HTML，或填 status 查钉版",
        '<html data-composition-id="main" '
        'data-composition-duration="5"><body>'
        '<div id="stage"></div></body></html>', {}),
    "platform-dirs-check": ("粘贴应用名，如 Jarvis", "Jarvis", {}),
    "instance-lock-check": ("粘贴锁名，如 jarvis", "jarvis", {}),
    "json-codec-check": ("粘贴一段 JSON", '{"供应商": "甲", "数量": 100}', {}),
    "rate-limit-check": ("填限流名字，如 supplier-api", "supplier-api",
                         {"limit": 3, "window_seconds": 60, "hits": 5}),
    "dot-path-check": ("粘贴 JSON；options path 填点号路径，"
                       "如 items.0.price",
                       '{"items": [{"price": 7.19, "qty": 500}]}',
                       {"path": "items.0.price"}),
    "keyring-check": ("填 status 查系统钥匙串状态", "status", {}),
    "circuit-breaker-check": ("填熔断名字，如 supplier-api",
                              "supplier-api",
                              {"fail_max": 3, "failures": 5}),
    "lru-cache-check": ("粘贴逗号分隔键序列，如 a,b,a,c；"
                        "options capacity 填缓存容量",
                        "a,b,a,c", {"capacity": 2}),
    "ttl-cache-check": ("粘贴逗号分隔键序列，如 supplier,price；"
                        "options 填 ttl_seconds/advance_seconds/"
                        "max_entries",
                        "supplier,price",
                        {"ttl_seconds": 60, "advance_seconds": 61,
                         "max_entries": 10}),
    "trash-check": ("填 status 查回收站状态", "status", {}),
    "fulltext-check": ("填 status 查全文检索引擎状态", "status", {}),
    "fake-data": ("填种子数字，如 42；options count 条数、"
                  "locale 地区，如 zh_CN",
                  "42", {"count": 3, "locale": "zh_CN"}),
    "mongo-uri-check": ("粘贴 MongoDB 连接串",
                        "mongodb://db.example.com:27017/shop", {}),
    "postgres-dsn-check": ("粘贴 PostgreSQL 连接串",
                           "postgresql://db.example.com:5432/shop",
                           {}),
    "chart-spec": ("粘贴 JSON 数据行数组，options x/y 字段名、"
                   "mark 图表类型",
                   '[{"month": "Jan", "sales": 10},'
                   ' {"month": "Feb", "sales": 25}]',
                   {"x": "month", "y": "sales", "mark": "bar"}),
    "amqp-url-check": ("粘贴 AMQP 连接串",
                       "amqp://mq.example.com:5672/prod", {}),
    "freefall-check": ("输入 status 查 freefall 桌面智能体预置状态", "status", {}),
    "openclaw-check": ("输入 status 查 OpenClaw 整机助手预置状态", "status", {}),
    "hermes-check": ("输入 status 查 Hermes 整机助手预置状态", "status", {}),
    "opencode-check": ("输入 status 查 OpenCode 整机助手预置状态", "status", {}),
    "orca-check": ("输入 status 查 Orca 整机助手预置状态", "status", {}),
    "deepseek-harness-check": ("输入 status 查 DeepSeek Harness 预置状态", "status", {}),
    "goose-check": ("输入 status 查 goose 整机智能体预置状态", "status", {}),
    "t3code-check": ("输入 status 查 T3 Code 整机控制面预置状态", "status", {}),
    "paperclip-check": ("输入 status 查 Paperclip 整机管理面预置状态", "status", {}),
    "rakazo-check": ("输入 status 查 Rakazo 整机智能体预置状态", "status", {}),
    "ortools-check": ("输入 status 查 OR-Tools 优化求解器预置状态", "status", {}),
    "biome-check": ("输入 status 查 Biome 前端格式化检查预置状态", "status", {}),
    "ty-check": ("输入 status 查 ty Python 类型检查预置状态", "status", {}),
    "vllm-check": ("输入 status 查 vLLM 本地模型服务预置状态", "status", {}),
    "ollama-check": ("输入 status 查 Ollama 本地模型运行预置状态", "status", {}),
    "llama-cpp-check": ("输入 status 查 llama.cpp 本地模型推理预置状态", "status", {}),
    "comfyui-check": ("输入 status 查 ComfyUI 生图生视频节点图预置状态", "status", {}),
    "agent-reach-check": ("输入 status 查 Agent-Reach 互联网之眼"
                          "预置状态", "status", {}),
    "horizon-check": ("输入 status 查 Horizon 新闻雷达"
                      "预置状态", "status", {}),
    "deno-check": ("输入 status 查 Deno JS/TS 运行时"
                   "预置状态", "status", {}),
    "ruff-check": ("输入 status 查 Ruff Python 检查"
                   "预置状态", "status", {}),
    "uv-check": ("输入 status 查 uv Python 包管理"
                 "预置状态", "status", {}),
    "vite-check": ("输入 status 查 vite 前端构建"
                   "权威状态", "status", {}),
    "oxc-check": ("输入 status 查 oxc JS/TS 检查"
                  "预置状态", "status", {}),
    "esbuild-check": ("输入 status 查 esbuild JS/TS 打包"
                      "预置状态", "status", {}),
    "rolldown-check": ("输入 status 查 rolldown JS/TS 打包"
                       "预置状态", "status", {}),
    "three-check": ("输入 status 查 three.js 3D 引擎"
                    "权威状态", "status", {}),
    "r3f-check": ("输入 status 查 React Three Fiber 3D "
                  "渲染预置状态", "status", {}),
    "openmausbot-check": ("输入 status 查 OpenMausBot 整机"
                          "智能体预置状态", "status", {}),
    "kafka-bootstrap-check": ("粘贴 Kafka 代理列表",
                              "broker1.example.com:9092,"
                              "broker2.example.com:9092", {}),
    "nats-url-check": ("粘贴 NATS 服务器地址列表",
                       "nats://nats1.example.com:4222,"
                       "tls://nats2.example.com:4222", {}),
    "faststream-spec-check": ("粘贴 NATS subject 列表",
                              "orders.created,orders.shipped", {}),
    "minio-endpoint-check": ("粘贴 S3 端点列表",
                             "https://s3.example.com:9000/my-bucket",
                             {}),
    "psutil-check": ("填 status 查主机指标采样状态", "status", {}),
    "latex-mathml": ("粘贴 LaTeX 公式，如 x^2 + \\frac{1}{2}",
                     r"x^2 + \frac{1}{2}", {}),
    "qr-generate": ("粘贴文字或链接，如 WhatsApp 链接；"
                    "options error 填 l/m/q/h",
                    "https://wa.me/85298718421", {"error": "m"}),
    "icalendar-check": ("填 status 查日历文件引擎状态", "status", {}),
    "html-to-markdown": ("粘贴 HTML 片段，如 <h1>标题</h1><p>正文</p>",
                         "<h1>报价</h1><p>单价 <b>$7.19</b></p>"
                         "<ul><li>MOQ 500</li></ul>", {}),
    "cron-next": ("输入 cron 表达式，如 0 9 * * 1（每周一 9 点）；"
                  "options count 填个数", "0 9 * * 1", {"count": 5}),
    "toml-edit": ("输入 TOML 配置（注释会保留）；"
                  "options keys 键路径、value 新值",
                  '# 名字\nname = "old"\n',
                  {"keys": ["name"], "value": "new"}),
    "diff-summary": ("粘贴补丁内容，如 --- a/x.txt 开头的 diff",
                     "--- a/price.txt\n+++ b/price.txt\n"
                     "@@ -1 +1 @@\n-old\n+new\n", {}),
    "feed-parse": ("粘贴 RSS/Atom XML，如 <rss> 开头的订阅源",
                   '<rss version="2.0"><channel><title>动态</title>'
                   "<item><title>新品</title>"
                   "<link>https://example.com/a</link></item>"
                   "</channel></rss>", {}),
    "hosts-check": ("粘贴 hosts 文本，如 127.0.0.1 localhost",
                    "127.0.0.1 localhost\n"
                    "192.168.1.10 printer.local\n", {}),
    "json-schema": ("粘贴 JSON，如 {\"name\": \"jar\", \"qty\": 1000}；"
                    "options schema 填 JSON Schema",
                    '{"name": "jar", "qty": 1000}',
                    {"schema": {
                        "type": "object",
                        "required": ["name", "qty"],
                        "properties": {
                            "name": {"type": "string"},
                            "qty": {"type": "integer",
                                    "minimum": 1}}}}),
    "bib-check": ("粘贴 BibTeX，如 @article{doe2024, title={...}}",
                  "@article{doe2024, title={Hello World}, "
                  "year={2024}}\n", {}),
    "ipynb-check": ("粘贴 .ipynb 内容，如 {\"cells\": [...]}",
                    '{"cells": [{"cell_type": "code", '
                    '"execution_count": 1, "metadata": {}, '
                    '"outputs": [], "source": "print(1)"}], '
                    '"metadata": {"kernelspec": '
                    '{"name": "python3", "display_name": '
                    '"Python 3", "language": "python"}, '
                    '"language_info": '
                    '{"name": "python"}}, "nbformat": 4, '
                    '"nbformat_minor": 5}', {}),
    "ris-check": ("粘贴 RIS，如 TY  - JOUR 后接 TI/PY/ER 行",
                  "TY  - JOUR\nTI  - Hello World\n"
                  "PY  - 2024\nER  - \n", {}),
    "enw-check": ("粘贴 EndNote，如 %0 Journal Article 后接 %T/%D 行",
                  "%0 Journal Article\n%T Hello World\n"
                  "%D 2024\n", {}),
    "ged-check": ("粘贴 GEDCOM，如 0 HEAD 后接 0 @I1@ INDI 行",
                  "0 HEAD\n1 GEDC\n2 VERS 7.0\n"
                  "0 @I1@ INDI\n1 NAME Jane /Doe/\n"
                  "0 TRLR\n", {}),
    "geojson-check": ("粘贴 GeoJSON，如 {\"type\": "
                      "\"FeatureCollection\", ...}",
                      '{"type": "FeatureCollection", "features": '
                      '[{"type": "Feature", "geometry": '
                      '{"type": "Point", "coordinates": '
                      '[121.5, 31.2]}, "properties": '
                      '{"name": "depot"}}]}', {}),
    "vcard-check": ("粘贴 .vcf 内容，如 BEGIN:VCARD ... END:VCARD",
                    "BEGIN:VCARD\nVERSION:3.0\nFN:Example Person\n"
                    "EMAIL:person@example.com\nEND:VCARD\n", {}),
    "org-check": ("粘贴 .org 内容，如 * TODO 任务",
                  "#+TITLE: Example\n* TODO Example task\n"
                  "** DONE Example subtask\n", {}),
    "mediawiki-check": ("粘贴 .mediawiki 内容，如 = 标题 =",
                        "= Example =\n== Section ==\n"
                        "* item\n[[Page]]\n", {}),
    "nbib-check": ("粘贴 PubMed .nbib，如 PMID- 行后接 PT  - 行",
                   "PMID- 12345678\nTI  - Example Title\n"
                   "PT  - Journal Article\n\n", {}),
    "gpx-check": ("粘贴 .gpx 内容，如 <gpx> 里带 <wpt>/<trkpt>",
                  '<gpx version="1.1" '
                  'xmlns="http://www.topografix.com/GPX/1/1">'
                  '<wpt lat="31.2" lon="121.5"/></gpx>', {}),
    "kml-check": ("粘贴 .kml 内容，如 <kml> 里带 <Placemark>",
                  '<kml xmlns="http://www.opengis.net/kml/2.2">'
                  '<Document><Placemark><Point>'
                  '<coordinates>121.5,31.2,0</coordinates>'
                  '</Point></Placemark></Document></kml>', {}),
    "gemtext-check": ("粘贴 .gmi 内容，如 # 标题",
                      "# Example\n## Section\n"
                      "=> gemini://example.com Example\n"
                      "* item\n", {}),
    "fountain-check": ("粘贴 .fountain 内容，如 INT. 房间 - 白天",
                       "Title: Example\n\nINT. ROOM - DAY\n\n"
                       "HERO\nHello.\n", {}),
    "opml-check": ("粘贴 .opml 内容，如 <opml> 里带订阅 outline",
                   '<opml version="2.0"><head><title>Example</title>'
                   '</head><body><outline text="Example Feed" '
                   'type="rss" xmlUrl="https://example.com/feed.xml"/>'
                   '</body></opml>', {}),
    "tcx-check": ("粘贴 .tcx 内容，如 <TrainingCenterDatabase> 里带活动",
                  '<TrainingCenterDatabase '
                  'xmlns="http://www.garmin.com/xmlschemas/'
                  'TrainingCenterDatabase/v2"><Activities>'
                  '<Activity Sport="Running"><Lap><Track>'
                  '<Trackpoint/></Track></Lap></Activity>'
                  '</Activities></TrainingCenterDatabase>', {}),
    "osm-check": ("粘贴 .osm 内容，如 <osm> 里带节点",
                  '<osm version="0.6"><node id="1" lat="31.2" '
                  'lon="121.5"><tag k="name" v="Example"/></node>'
                  '</osm>', {}),
    "textile-check": ("粘贴 .textile 内容，如 h1. 标题",
                      "h1. Example\n\np. Para with "
                      "\"link\":https://example.com\n\n* item", {}),
    "musicxml-check": ("粘贴 .musicxml 内容，如 <score-partwise> "
                       "里带声部",
                       '<score-partwise version="4.0">'
                       '<part id="P1"><measure number="1">'
                       '<note><pitch><step>C</step></pitch></note>'
                       '</measure></part></score-partwise>', {}),
    "creole-check": ("粘贴 .creole 内容，如 = 标题",
                     "= Example\n\nPara with **bold** and "
                     "[[https://example.com|link]]\n\n* item", {}),
    "tex-check": ("粘贴 .tex 内容，如 \\documentclass{article}",
                  "\\documentclass{article}\n\\begin{document}\n"
                  "\\section{Example}\nText.\n\\end{document}", {}),
    "svg-check": ("粘贴 .svg 内容，如 <svg> 里带形状",
                  '<svg xmlns="http://www.w3.org/2000/svg" '
                  'viewBox="0 0 10 10">'
                  '<rect width="5" height="5"/></svg>', {}),
    "adoc-check": ("粘贴 .adoc 内容，如 = 标题",
                   "= Example\n\n== Section\n\n"
                   "Para with link:https://example.com[link]\n\n"
                   "* item", {}),
    "rst-check": ("粘贴 .rst 内容，如标题下划等号线",
                  "Example\n=======\n\nSection\n-------\n\n"
                  "Para with `link <https://example.com>`_\n\n"
                  "- item", {}),
    "pod-check": ("粘贴 .pod 内容，如 =head1 标题",
                  "=pod\n\n=head1 Example\n\n"
                  "Para B<bold> L<https://example.com>\n\n"
                  "=cut", {}),
    "markdown-check": ("粘贴 .md 内容，如 # 标题",
                       "# Example\n\n## Section\n\n"
                       "Para with [link](https://example.com)\n\n"
                       "- item", {}),
}


class TextToolRunRequest(BaseModel):
    text: str = Field(..., max_length=100000)
    options: Dict[str, Any] = Field(default_factory=dict)


def _bad(message: str) -> HTTPException:
    return HTTPException(status_code=400, detail=message)


def _run_language_detect(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.language_detect import detect_languages

    ranked = detect_languages(text, options.get("limit", 3))
    if ranked is None:
        raise _bad("cannot detect language from this text")
    return {"ranked": [
        {"lang": lang, "probability": probability}
        for lang, probability in ranked]}


def _run_emoji_list(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common import emoji_text

    mode = options.get("mode", "list")
    if mode == "list":
        found = emoji_text.list_emojis(text)
        if found is None:
            raise _bad("cannot list emojis in this text")
        return {"items": [
            {"start": start, "end": end, "emoji": emoji, "name": name}
            for start, end, emoji, name in found]}
    converters: Dict[str, Callable[[object], Any]] = {
        "demojize": emoji_text.demojize_text,
        "emojize": emoji_text.emojize_text,
        "strip": emoji_text.strip_emojis,
    }
    convert = converters.get(mode) if isinstance(mode, str) else None
    if convert is None:
        raise _bad("unknown emoji mode")
    result = convert(text)
    if result is None:
        raise _bad("cannot convert emojis in this text")
    return {"text": result}


def _run_kana_convert(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common import kana_text

    converters: Dict[str, Callable[[object], Any]] = {
        "hira2kata": kana_text.hiragana_to_katakana,
        "kata2hira": kana_text.katakana_to_hiragana,
        "romaji": kana_text.kana_to_romaji,
        "halfwidth": kana_text.to_halfwidth,
        "fullwidth": kana_text.to_fullwidth,
    }
    mode = options.get("mode", "romaji")
    convert = converters.get(mode) if isinstance(mode, str) else None
    if convert is None:
        raise _bad("unknown kana mode")
    result = convert(text)
    if result is None:
        raise _bad("cannot convert this text")
    return {"text": result}


def _run_cron_describe(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.cron_describe import describe_cron

    description = describe_cron(text, options.get("locale", "zh_CN"))
    if description is None:
        raise _bad("invalid cron expression or locale")
    return {"description": description}


def _run_grapheme_split(text: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.grapheme_text import grapheme_count, grapheme_split

    clusters = grapheme_split(text)
    count = grapheme_count(text)
    if clusters is None or count is None:
        raise _bad("cannot split this text into graphemes")
    return {"clusters": clusters, "count": count}


def _run_code_highlight(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.code_highlight import tokenize_code

    tokens = tokenize_code(text, options.get("language", "python"))
    if tokens is None:
        raise _bad("unknown language or cannot tokenise this code")
    return {"tokens": [
        {"type": kind, "text": chunk} for kind, chunk in tokens]}


def _run_css_parse(text: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.css_parse import parse_stylesheet

    rules = parse_stylesheet(text)
    if rules is None:
        raise _bad("cannot parse this stylesheet")
    return {"rules": rules}


def _run_slug_text(text: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.slug_text import slug_text

    slug = slug_text(text)
    if slug is None:
        raise _bad("cannot slugify this text")
    return {"slug": slug}


def _run_pinyin_convert(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.pinyin_convert import pinyin_initials, to_pinyin

    mode = options.get("mode", "pinyin")
    if mode == "initials":
        initials = pinyin_initials(text)
        if initials is None:
            raise _bad("cannot convert this text to pinyin initials")
        return {"initials": initials}
    if mode not in ("pinyin", "tones"):
        raise _bad("unknown pinyin mode")
    pinyin = to_pinyin(text, tones=(mode == "tones"))
    if pinyin is None:
        raise _bad("cannot convert this text to pinyin")
    return {"pinyin": pinyin}


def _run_fuzzy_match(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.fuzzy_match import best_match, similarity

    choices = options.get("choices")
    if isinstance(choices, list) and choices:
        hit = best_match(text, choices)
        if hit is None:
            raise _bad("cannot fuzzy-match this text")
        return {"best": hit[0], "score": hit[1]}
    other = options.get("other")
    if isinstance(other, str):
        score = similarity(text, other)
        if score is None:
            raise _bad("cannot fuzzy-match this text")
        return {"similarity": score}
    raise _bad("fuzzy-match needs options.choices or options.other")


def _run_text_repair(text: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.text_repair import repair_text

    if not text.strip():
        raise _bad("cannot repair empty text")
    result = repair_text(text)
    if result is None:
        raise _bad("cannot repair this text")
    return {"text": result}


def _run_english_inflect(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.english_inflect import (
        number_words,
        plural_noun,
        singular_noun,
    )

    mode = options.get("mode", "plural")
    if mode == "plural":
        plural = plural_noun(text, options.get("count"))
        if plural is None:
            raise _bad("cannot pluralise this word")
        return {"plural": plural}
    if mode == "singular":
        singular = singular_noun(text)
        if singular is None:
            raise _bad("cannot singularise this word")
        return {"singular": singular}
    if mode == "number-words":
        try:
            number = int(text.strip())
        except (ValueError, AttributeError):
            raise _bad("number-words needs an integer text")
        words = number_words(number)
        if words is None:
            raise _bad("cannot spell this number")
        return {"words": words}
    raise _bad("unknown english-inflect mode")


def _run_phonetic_code(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.phonetic_code import phonetic_code

    algorithm = options.get("algorithm", "soundex")
    code = phonetic_code(text.strip(), algorithm)
    if code is None:
        raise _bad("cannot phonetically encode this text")
    return {"code": code, "algorithm": algorithm}


def _run_natural_sort(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.natural_sort import natural_sorted

    items = options.get("items")
    if items is None:
        items = [line.strip() for line in text.splitlines() if line.strip()]
    if not items:
        raise _bad("natural-sort needs names to sort")
    result = natural_sorted(items)
    if result is None:
        raise _bad("cannot natural-sort these names")
    return {"items": result}


def _run_safe_filename(text: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.filename_sanitize import safe_filename

    result = safe_filename(text.strip())
    if result is None:
        raise _bad("cannot make a safe filename from this text")
    return {"filename": result}


def _run_duration_parse(text: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.duration_parse import parse_duration_seconds

    result = parse_duration_seconds(text)
    if result is None:
        raise _bad("cannot parse this duration")
    return {"seconds": result}


def _run_human_format(text: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.human_format import human_size

    try:
        number = float(text.strip())
    except (ValueError, AttributeError):
        raise _bad("human-format needs a byte count")
    result = human_size(number)
    if result is None:
        raise _bad("cannot format this byte count")
    return {"text": result}


def _run_keyword_extract(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.keyword_extract import (
        extract_keywords,
        replace_keywords,
    )

    keywords = options.get("keywords")
    mode = options.get("mode", "extract")
    if mode == "replace":
        replaced = replace_keywords(text, keywords)
        if replaced is None:
            raise _bad("cannot replace keywords in this text")
        return {"text": replaced}
    if mode != "extract":
        raise _bad("unknown keyword-extract mode")
    found = extract_keywords(text, keywords)
    if found is None:
        raise _bad("cannot extract keywords from this text")
    return {"keywords": found}


def _run_template_extract(text: str,
                          options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.template_parse import extract_fields

    fields = extract_fields(options.get("template"), text)
    if fields is None:
        raise _bad("text does not match this template")
    return {"fields": fields}


def _run_json_query(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    import json

    from src.common.json_query import query_json

    try:
        document = json.loads(text)
    except (ValueError, TypeError):
        raise _bad("text is not valid JSON")
    result = query_json(options.get("expression"), document)
    if result is None:
        raise _bad("invalid expression or no match")
    return {"value": result}


def _run_domain_split(text: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.domain_suffix import domain_parts

    parts = domain_parts(text.strip())
    if parts is None:
        raise _bad("cannot split this domain")
    return parts


def _run_base58_codec(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.base58_codec import (
        base58_decode,
        base58_decode_check,
        base58_encode,
        base58_encode_check,
    )

    mode = options.get("mode", "encode")
    if mode in ("encode", "encode-check"):
        encode = base58_encode if mode == "encode" else base58_encode_check
        result = encode(text.encode("utf-8"))
        if result is None:
            raise _bad("cannot base58-encode this text")
        return {"text": result}
    if mode in ("decode", "decode-check"):
        decode = base58_decode if mode == "decode" else base58_decode_check
        raw = decode(text.strip())
        if raw is None:
            raise _bad("cannot base58-decode this text")
        try:
            decoded = raw.decode("utf-8")
        except UnicodeDecodeError:
            decoded = None
        return {"text": decoded, "hex": raw.hex()}
    raise _bad("unknown base58-codec mode")


def _run_language_tag(text: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.language_tag import language_tag_info

    info = language_tag_info(text.strip())
    if info is None:
        raise _bad("cannot standardise this language tag")
    return info


def _run_sql_summary(text: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.sql_summary import sql_summary

    summary = sql_summary(text)
    if summary is None:
        raise _bad("cannot summarise this SQL text")
    return {**summary, "types": list(summary["types"])}


def _run_hijri_calendar(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.hijri_calendar import (
        gregorian_to_hijri,
        hijri_to_gregorian,
    )

    parts = text.strip().split("-")
    if len(parts) != 3 or not all(
            part.isdigit() and len(part) == size
            for part, size in zip(parts, (4, 2, 2))):
        raise _bad("date must be YYYY-MM-DD")
    year, month, day = (int(part) for part in parts)
    mode = options.get("mode", "gregorian")
    if mode == "gregorian":
        converted = gregorian_to_hijri(year, month, day)
        key = "hijri"
    elif mode == "hijri":
        converted = hijri_to_gregorian(year, month, day)
        key = "gregorian"
    else:
        raise _bad("unknown hijri-calendar mode")
    if converted is None:
        raise _bad("date outside the Umm al-Qura table range")
    return {key: {"year": converted[0], "month": converted[1],
                  "day": converted[2]}}


def _parse_pair(text: object) -> tuple | None:
    if not isinstance(text, str):
        return None
    parts = text.strip().split(",")
    if len(parts) != 2:
        return None
    try:
        return float(parts[0].strip()), float(parts[1].strip())
    except ValueError:
        return None


def _run_css_color(text: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.css_color import css_color_info

    info = css_color_info(text.strip())
    if info is None:
        raise _bad("not a defined CSS colour name or hex value")
    return {**info, "rgb": list(info["rgb"]),
            "rgb_percent": list(info["rgb_percent"])}


def _run_geo_distance(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.geo_distance import (
        geodesic_bearing_deg,
        geodesic_distance_m,
    )

    start = _parse_pair(text)
    end = _parse_pair(options.get("other"))
    if start is None or end is None:
        raise _bad("geo-distance needs text lat,lon and options.other")
    distance = geodesic_distance_m(start[0], start[1], end[0], end[1])
    if distance is None:
        raise _bad("coordinates out of range")
    return {"distance_m": distance,
            "bearing_deg": geodesic_bearing_deg(
                start[0], start[1], end[0], end[1])}


def _run_utm_convert(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.utm_convert import latlon_to_utm, utm_to_latlon

    mode = options.get("mode", "latlon")
    if mode == "latlon":
        pair = _parse_pair(text)
        if pair is None:
            raise _bad("utm-convert needs text lat,lon")
        converted = latlon_to_utm(pair[0], pair[1])
        if converted is None:
            raise _bad("coordinates outside the UTM latitude band")
        return {"easting": converted[0], "northing": converted[1],
                "zone": converted[2], "letter": converted[3]}
    if mode == "utm":
        parts = [part.strip() for part in text.strip().split(",")]
        if len(parts) != 4:
            raise _bad("utm mode needs text easting,northing,zone,letter")
        try:
            easting, northing = float(parts[0]), float(parts[1])
            zone = int(parts[2])
        except ValueError:
            raise _bad("utm mode needs numeric easting/northing/zone")
        converted = utm_to_latlon(easting, northing, zone, parts[3])
        if converted is None:
            raise _bad("UTM coordinates out of range")
        return {"latitude": converted[0], "longitude": converted[1]}
    raise _bad("unknown utm-convert mode")


def _run_sun_times(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.sun_times import moon_phase, sun_times

    pair = _parse_pair(text)
    date = options.get("date")
    timezone = options.get("timezone")
    if pair is None or not isinstance(date, str) \
            or not isinstance(timezone, str):
        raise _bad("sun-times needs text lat,lon and options.date/timezone")
    result = sun_times(pair[0], pair[1], date, timezone)
    phase = moon_phase(date)
    if result is None or phase is None:
        raise _bad("coordinates, date or timezone out of range")
    return {**result, "moon_phase": phase}


def _run_holiday_calendar(text: str,
                          options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.holiday_calendar import holiday_name, holidays_in_year

    country = options.get("country")
    mode = options.get("mode", "date")
    if mode == "year":
        try:
            year = int(text.strip())
        except (ValueError, AttributeError):
            raise _bad("year mode needs a year text")
        days = holidays_in_year(country, year)
        if days is None:
            raise _bad("unknown country or year out of range")
        return {"holidays": [list(day) for day in days]}
    if mode != "date":
        raise _bad("unknown holiday-calendar mode")
    # Unknown country must fail closed, not read as "not a holiday":
    # probe the year listing first, then answer the date.
    parts = text.strip().split("-")
    if len(parts) != 3 or not parts[0].isdigit():
        raise _bad("date must be YYYY-MM-DD")
    if holidays_in_year(country, int(parts[0])) is None:
        raise _bad("unknown country")
    return {"holiday": holiday_name(country, text.strip())}


def _run_locale_format(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    import datetime

    from src.common.locale_format import (
        format_currency_local,
        format_date_local,
        format_decimal_local,
    )

    mode = options.get("mode", "date")
    locale = options.get("locale", "zh_CN")
    if mode == "date":
        try:
            day = datetime.date.fromisoformat(text.strip())
        except (ValueError, AttributeError):
            raise _bad("date mode needs YYYY-MM-DD text")
        result = format_date_local(day, locale)
    elif mode in ("currency", "decimal"):
        try:
            number = float(text.strip())
        except (ValueError, AttributeError):
            raise _bad("locale-format needs a numeric text")
        if mode == "currency":
            result = format_currency_local(
                number, options.get("currency"), locale)
        else:
            result = format_decimal_local(number, locale)
    else:
        raise _bad("unknown locale-format mode")
    if result is None:
        raise _bad("unknown locale, currency or unformattable value")
    return {"text": result}


def _run_word_stem(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.word_stem import stem_words

    words = text.split()
    result = stem_words(words, options.get("language", "english"))
    if result is None:
        raise _bad("unknown language or unstemmable words")
    return result


def _run_unit_convert(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.unit_convert import convert_unit

    try:
        number = float(text.strip())
    except (ValueError, AttributeError):
        raise _bad("unit-convert needs a numeric text")
    result = convert_unit(number, options.get("from"), options.get("to"))
    if result is None:
        raise _bad("unknown or incompatible units")
    return {"value": result, "from": options.get("from"),
            "to": options.get("to")}


def _run_data_diff(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    import json

    from src.common.data_diff import diff_values

    if "other" not in options:
        raise _bad("data-diff needs options.other")
    try:
        document = json.loads(text)
    except (ValueError, TypeError):
        raise _bad("text is not valid JSON")
    ignore_order = options.get("ignore_order", False)
    if not isinstance(ignore_order, bool):
        raise _bad("ignore_order must be a boolean")
    diff = diff_values(document, options["other"],
                       ignore_order=ignore_order)
    if diff is None:
        raise _bad("cannot diff these values")
    return {"equal": diff == {}, "diff": diff}


def _run_phone_parse(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.phone_number import parse_phone_number

    result = parse_phone_number(text.strip(), options.get("region"))
    if result is None:
        raise _bad("invalid phone number or region")
    return result


def _run_yaml_edit(text: str,
                   options: dict[str, Any]) -> dict[str, Any]:
    from src.common.yaml_edit import edit_yaml_mapping_value

    if "keys" not in options or "value" not in options:
        raise _bad("yaml-edit needs options.keys and options.value")
    result = edit_yaml_mapping_value(text, options["keys"],
                                     options["value"])
    if result is None:
        raise _bad("cannot edit this YAML at that key path")
    return {"yaml": result}


def _run_zh_segment(text: str,
                    options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.zh_segment import segment_zh, zh_keywords

    top_k = options.get("top_k", 10)
    tokens = segment_zh(text)
    if tokens is None:
        raise _bad("cannot segment this text")
    keywords = zh_keywords(text, top_k)
    if keywords is None:
        raise _bad("top_k must be an integer between 1 and 100")
    return {"tokens": tokens, "count": len(tokens),
            "keywords": keywords}


def _run_display_width(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.display_width import char_width, text_width

    width = text_width(text)
    if width is None:
        raise _bad("cannot measure display width of this text")
    per_char = [char_width(ch) for ch in text]
    if any(w is None for w in per_char):
        raise _bad("cannot measure display width of this text")
    return {"width": width, "chars": len(text), "per_char": per_char}


def _run_barcode_generate(text: str,
                          options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.barcode_generate import generate_barcode_svg

    fmt = options.get("format", "code128")
    result = generate_barcode_svg(fmt, text.strip())
    if result is None:
        raise _bad("invalid barcode format or code for that format")
    return result


def _run_ordered_unique(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.ordered_unique import ordered_unique

    if "items" in options:
        source = options["items"]
    else:
        source = [line for line in text.splitlines() if line != ""]
    result = ordered_unique(source)
    if result is None or not result:
        raise _bad("items must be a non-empty list of same-type "
                   "strings or integers (or one item per line)")
    return {"items": result, "count": len(result),
            "removed": len(source) - len(result)}


def _run_jsonl_codec(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.jsonl_codec import dump_jsonl, parse_jsonl

    mode = options.get("mode", "parse")
    if mode == "parse":
        rows = parse_jsonl(text)
        if rows is None or not rows:
            raise _bad("text must be non-empty JSON Lines, "
                       "one JSON value per line, no blank lines")
        return {"rows": rows, "count": len(rows)}
    if mode == "dump":
        result = dump_jsonl(options.get("rows"))
        if result is None:
            raise _bad("options.rows must be a list of JSON values "
                       "without null items")
        return {"jsonl": result, "count": len(options["rows"])}
    raise _bad("mode must be parse or dump")


def _run_frozen_mapping(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    import json

    from src.common.frozen_mapping import freeze_mapping, is_frozen

    if not text.strip().startswith("{"):
        raise _bad("text must be a non-empty JSON object "
                   "with scalar values, no duplicate keys")
    try:
        pairs = json.loads(
            text, object_pairs_hook=lambda p: p,
            parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
    except Exception:
        raise _bad("text must be a JSON object with scalar values")
    if not isinstance(pairs, list) or not pairs:
        raise _bad("text must be a non-empty JSON object "
                   "with scalar values, no duplicate keys")
    frozen = freeze_mapping(pairs)
    if frozen is None or not is_frozen(frozen):
        raise _bad("text must be a non-empty JSON object "
                   "with scalar values, no duplicate keys")
    return {"mapping": dict(frozen), "count": len(frozen),
            "hashable": True}


def _run_dead_code_scan(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.dead_code_scan import scan_dead_code

    if not text.strip():
        raise _bad("text must be non-empty Python source")
    findings = scan_dead_code({"input.py": text},
                              options.get("min_confidence", 60))
    if findings is None:
        raise _bad("text must be valid Python source")
    return {"findings": findings, "count": len(findings)}


def _run_file_type_sniff(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.base64_codec import b64_decode
    from src.common.file_sniff import sniff_file_type

    if not text.strip():
        raise _bad("text must be non-empty base64 file content")
    try:
        raw = b64_decode(text.strip())
    except Exception:
        raise _bad("text must be valid base64")
    kind = sniff_file_type(raw)
    if kind is None:
        raise _bad("no known file type matches the content")
    return {"extension": kind["extension"], "mime": kind["mime"],
            "bytes": len(raw)}


def _run_graph_path(text: str,
                    options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.graph_algo import connected_components, shortest_path

    source, target = options.get("source"), options.get("target")
    if type(source) is not str or not source.strip() or \
            type(target) is not str or not target.strip():
        raise _bad("options source and target are required")
    edges = []
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        if len(parts) not in (2, 3):
            raise _bad("each line must be: from to [weight]")
        weight = 1.0
        if len(parts) == 3:
            try:
                weight = float(parts[2])
            except ValueError:
                raise _bad("edge weight must be a number")
        edges.append((parts[0], parts[1], weight))
    if not edges:
        raise _bad("text must contain at least one edge line")
    path = shortest_path(edges, source.strip(), target.strip())
    if path is None:
        raise _bad("no path between source and target, or bad edges")
    return {"path": path, "hops": len(path) - 1,
            "components": connected_components(edges),
            "edges": len(edges)}


def _run_cbor_codec(text: str,
                    options: Dict[str, Any]) -> Dict[str, Any]:
    import json

    from src.common.cbor_codec import cbor_pack, cbor_unpack
    from src.common.base64_codec import b64_decode, b64_encode

    mode = options.get("mode", "encode")
    if mode not in ("encode", "decode"):
        raise _bad("mode must be encode or decode")
    if not text.strip():
        raise _bad("text must not be empty")
    if mode == "encode":
        try:
            value = json.loads(text)
        except ValueError:
            raise _bad("text must be valid JSON")
        packed = cbor_pack(value)
        if packed is None:
            raise _bad("value cannot be packed as CBOR")
        return {"base64": b64_encode(packed),
                "bytes": len(packed)}
    try:
        raw = b64_decode(text)
    except ValueError:
        raise _bad("text must be valid base64 CBOR")
    value = cbor_unpack(raw)
    if value is None:
        raise _bad("cannot unpack CBOR payload")

    def _jsonable(item: Any) -> Any:
        if isinstance(item, bytes):
            return {"$bytes_base64":
                    b64_encode(item)}
        if isinstance(item, list):
            return [_jsonable(v) for v in item]
        if isinstance(item, dict):
            return {k: _jsonable(v) for k, v in item.items()}
        return item

    return {"value": _jsonable(value), "bytes": len(raw)}


def _run_code_complexity(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.code_complexity import scan_complexity

    if not text.strip():
        raise _bad("text must be non-empty Python source")
    findings = scan_complexity({"input.py": text})
    if findings is None:
        raise _bad("text must be valid Python source")
    return {"findings": findings, "count": len(findings),
            "max_complexity": max(
                (f["complexity"] for f in findings), default=0)}


def _run_json_patch(text: str,
                    options: Dict[str, Any]) -> Dict[str, Any]:
    import json

    from src.common.json_patch import apply_json_patch, make_json_patch

    if not text.strip():
        raise _bad("text must be non-empty JSON")
    try:
        document = json.loads(text)
    except ValueError:
        raise _bad("text must be valid JSON")
    if "patch" in options:
        value = apply_json_patch(document, options["patch"])
        if value is None and document is not None:
            raise _bad("patch cannot be applied to this JSON")
        return {"value": value}
    if "target" not in options:
        raise _bad("options.target or options.patch is required")
    patch = make_json_patch(document, options["target"])
    if patch is None:
        raise _bad("cannot make a JSON Patch for this target")
    return {"patch": patch, "ops": len(patch)}


def _run_grammar_parse(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.grammar_parse import parse_with_grammar

    if not text.strip():
        raise _bad("text must be non-empty")
    grammar = options.get("grammar")
    if not isinstance(grammar, str) or not grammar.strip():
        raise _bad("options.grammar (EBNF) is required")
    tree = parse_with_grammar(grammar, text)
    if tree is None:
        raise _bad("text does not parse under this grammar")
    return {"tree": tree}


def _run_brotli_codec(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    import binascii

    from src.common.brotli_compress import brotli_compress, brotli_decompress
    from src.common.base64_codec import b64_decode, b64_encode

    if not text.strip():
        raise _bad("text must be non-empty")
    mode = options.get("mode", "encode")
    if mode not in ("encode", "decode"):
        raise _bad("options.mode must be encode or decode")
    if mode == "decode":
        try:
            raw = b64_decode(text)
        except (binascii.Error, ValueError):
            raise _bad("text must be valid base64 Brotli")
        out = brotli_decompress(raw, max_output_size=1_000_000)
        if out is None:
            raise _bad("cannot decompress Brotli payload")
        try:
            return {"text": out.decode("utf-8"), "bytes_in": len(raw),
                    "bytes_out": len(out)}
        except UnicodeDecodeError:
            raise _bad("decompressed payload is not UTF-8 text")
    quality = options.get("quality", 5)
    if isinstance(quality, bool) or not isinstance(quality, int) \
            or not 0 <= quality <= 11:
        raise _bad("options.quality must be an integer 0-11")
    data = text.encode("utf-8")
    packed = brotli_compress(data, quality=quality)
    if packed is None:
        raise _bad("cannot compress text with Brotli")
    return {"base64": b64_encode(packed),
            "bytes_in": len(data), "bytes_out": len(packed)}


def _run_semver_compare(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.semver_compare import compare_semver, parse_semver

    version = text.strip()
    parts = parse_semver(version)
    if parts is None:
        raise _bad("text must be a strict SemVer version, e.g. 2.0.0")
    other = options.get("other")
    if other is None:
        return {"version": version, "parts": parts,
                "comparison": None, "newer": None}
    if not isinstance(other, str) or not other.strip():
        raise _bad("options.other must be a strict SemVer version")
    other = other.strip()
    comparison = compare_semver(version, other)
    if comparison is None:
        raise _bad("options.other must be a strict SemVer version")
    newer = version if comparison > 0 else other if comparison < 0 else None
    return {"version": version, "parts": parts, "other": other,
            "comparison": comparison, "newer": newer}


def _run_interval_overlap(text: str,
                          options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.interval_overlap import overlapping, point_hits

    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 2)
        if len(parts) != 3:
            raise _bad("each line must be: begin end label")
        try:
            begin, end = float(parts[0]), float(parts[1])
        except ValueError:
            raise _bad("begin/end must be numbers")
        rows.append([begin, end, parts[2]])
    if not rows:
        raise _bad("text must list at least one interval")
    if "point" in options:
        point = options["point"]
        if isinstance(point, bool) or not isinstance(point, (int, float)):
            raise _bad("options.point must be a number")
        found = point_hits(rows, point)
        query = {"point": point}
    elif "begin" in options or "end" in options:
        begin, end = options.get("begin"), options.get("end")
        if (isinstance(begin, bool) or isinstance(end, bool)
                or not isinstance(begin, (int, float))
                or not isinstance(end, (int, float))):
            raise _bad("options.begin and options.end must be numbers")
        found = overlapping(rows, begin, end)
        query = {"begin": begin, "end": end}
    else:
        raise _bad("options.point or options.begin/end required")
    if found is None:
        raise _bad("invalid interval or query (begin must be < end)")
    return {"query": query, "hits": [
        {"begin": b, "end": e, "label": label} for b, e, label in found]}


def _run_sql_transpile(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.sql_transpile import transpile_sql

    read = options.get("read", "mysql")
    write = options.get("write", "postgres")
    if not isinstance(read, str) or not read.strip():
        raise _bad("options.read must be a dialect name, e.g. mysql")
    if not isinstance(write, str) or not write.strip():
        raise _bad("options.write must be a dialect name, e.g. postgres")
    read, write = read.strip().lower(), write.strip().lower()
    transpiled = transpile_sql(text, read, write)
    if transpiled is None:
        raise _bad("text must be one valid SQL statement in options.read, "
                   "and read/write must be known dialects")
    return {"read": read, "write": write, "transpiled": transpiled}


def _run_brace_expand(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.brace_expand import BraceExpandError, expand_brace_word

    word = text.strip()
    try:
        expanded = expand_brace_word(word)
    except BraceExpandError as exc:
        raise _bad("brace pattern rejected: " + exc.reason) from exc
    if expanded is None:
        raise _bad("text must be one brace pattern like "
                   "photos/{cat,dog}-{1..3}.jpg (no spaces or quotes)")
    return {"pattern": word, "count": len(expanded), "expanded": expanded}


def _run_short_id(text: str,
                  options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.short_id import short_id_decode, short_id_encode

    mode = options.get("mode", "encode")
    if mode not in ("encode", "decode"):
        raise _bad("options.mode must be encode or decode")
    if mode == "decode":
        numbers = short_id_decode(text.strip())
        if numbers is None:
            raise _bad("text must be one valid short ID")
        return {"mode": mode, "short_id": text.strip(),
                "numbers": numbers}
    min_length = options.get("min_length", 0)
    if isinstance(min_length, bool) or not isinstance(min_length, int) \
            or not 0 <= min_length <= 64:
        raise _bad("options.min_length must be an integer 0-64")
    stripped = text.strip()
    if stripped.startswith(",") or stripped.endswith(",") \
            or ",," in stripped.replace(" ", ""):
        raise _bad("text must list non-negative integers only")
    parts = [p for p in text.replace(",", " ").split()]
    if not parts or len(parts) > 64:
        raise _bad("text must list 1-64 non-negative integers")
    numbers = []
    for part in parts:
        if not part.isdigit():
            raise _bad("text must list non-negative integers only")
        numbers.append(int(part))
    short_id = short_id_encode(numbers, min_length)
    if short_id is None:
        raise _bad("numbers out of range for a short ID")
    return {"mode": mode, "numbers": numbers, "short_id": short_id,
            "note": "reversible obscuring, not encryption"}


def _run_poly_solve(text: str,
                    options: Dict[str, Any]) -> Dict[str, Any]:
    import re

    from src.common.symbolic_math import factor_polynomial, solve_polynomial

    stripped = text.strip()
    if stripped.startswith(",") or stripped.endswith(",") \
            or ",," in stripped.replace(" ", ""):
        raise _bad("text must list polynomial coefficients only")
    parts = [p for p in text.replace(",", " ").split()]
    if not 2 <= len(parts) <= 5:
        raise _bad("text must list 2-5 coefficients (degree 1-4), "
                   "highest degree first, e.g. 1, 0, -4")
    token_re = re.compile(r"^[+-]?\d+(?:/\d+)?$")
    for part in parts:
        if not token_re.match(part):
            raise _bad("coefficients must be integers or p/q fractions; "
                       "expression strings are never parsed")
    if int(parts[0].split("/")[0]) == 0:
        raise _bad("leading coefficient must not be zero")
    roots = solve_polynomial(parts)
    factored = factor_polynomial(parts)
    if roots is None or factored is None:
        raise _bad("coefficients out of range for exact solving")
    return {"coeffs": parts, "degree": len(parts) - 1,
            "roots": roots, "factored": factored}


def _run_msgpack_codec(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    import json
    import math

    from src.common.msgpack_codec import msgpack_pack, msgpack_unpack
    from src.common.base64_codec import b64_decode, b64_encode

    mode = options.get("mode", "encode")
    if mode not in ("encode", "decode"):
        raise _bad("mode must be encode or decode")
    if not text.strip():
        raise _bad("text must not be empty")
    if mode == "encode":
        try:
            value = json.loads(text)
        except ValueError:
            raise _bad("text must be valid JSON")

        def _finite(item: Any) -> bool:
            if isinstance(item, float):
                return math.isfinite(item)
            if isinstance(item, list):
                return all(_finite(v) for v in item)
            if isinstance(item, dict):
                return all(_finite(v) for v in item.values())
            return True

        if not _finite(value):
            raise _bad("numbers must be finite")
        packed = msgpack_pack(value)
        if packed is None:
            raise _bad("value cannot be packed as MessagePack")
        return {"base64": b64_encode(packed),
                "bytes": len(packed)}
    try:
        raw = b64_decode(text)
    except ValueError:
        raise _bad("text must be valid base64 MessagePack")
    value = msgpack_unpack(raw)
    # msgpack nil unpacks to None legitimately; only that exact
    # payload may read back as null, anything else None is corrupt.
    if value is None and raw != b"\xc0":
        raise _bad("cannot unpack MessagePack payload")

    def _jsonable(item: Any) -> Any:
        if isinstance(item, bytes):
            return {"$bytes_base64":
                    b64_encode(item)}
        if isinstance(item, list):
            return [_jsonable(v) for v in item]
        if isinstance(item, dict):
            return {k: _jsonable(v) for k, v in item.items()}
        return item

    return {"value": _jsonable(value), "bytes": len(raw)}


def _run_chinese_numerals(text: str,
                          options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.chinese_numerals import (
        arabic_to_chinese, chinese_to_arabic)

    mode = options.get("mode", "low")
    if mode not in ("low", "up", "rmb", "parse"):
        raise _bad("mode must be low, up, rmb or parse")
    if not text.strip():
        raise _bad("text must not be empty")
    if mode == "parse":
        value = chinese_to_arabic(text.strip())
        if value is None:
            raise _bad("cannot parse Chinese numerals")
        return {"value": value, "mode": mode}
    chinese = arabic_to_chinese(text.strip(), mode)
    if chinese is None:
        raise _bad("text must be a plain decimal number in range")
    return {"chinese": chinese, "mode": mode}


def _run_chinese_script(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.chinese_script import convert_chinese_script

    direction = options.get("direction", "s2t")
    if direction not in ("s2t", "t2s", "s2tw", "tw2s", "s2twp",
                         "tw2sp", "s2hk", "hk2s", "t2tw", "t2hk"):
        raise _bad("direction must be s2t, t2s, s2twp, s2hk or variant")
    if not text.strip():
        raise _bad("text must not be empty")
    converted = convert_chinese_script(text, direction)
    if converted is None:
        raise _bad("cannot convert Chinese script")
    return {"converted": converted, "direction": direction}


def _run_zstd_codec(text: str,
                    options: Dict[str, Any]) -> Dict[str, Any]:
    import binascii

    from src.common.zstd_compress import zstd_compress, zstd_decompress
    from src.common.base64_codec import b64_decode, b64_encode

    if not text.strip():
        raise _bad("text must be non-empty")
    mode = options.get("mode", "encode")
    if mode not in ("encode", "decode"):
        raise _bad("options.mode must be encode or decode")
    if mode == "decode":
        try:
            raw = b64_decode(text)
        except (binascii.Error, ValueError):
            raise _bad("text must be valid base64 Zstandard")
        out = zstd_decompress(raw, max_output_size=1_000_000)
        if out is None:
            raise _bad("cannot decompress Zstandard payload")
        try:
            return {"text": out.decode("utf-8"), "bytes_in": len(raw),
                    "bytes_out": len(out)}
        except UnicodeDecodeError:
            raise _bad("decompressed payload is not UTF-8 text")
    level = options.get("level", 3)
    if isinstance(level, bool) or not isinstance(level, int) \
            or not 1 <= level <= 22:
        raise _bad("options.level must be an integer 1-22")
    data = text.encode("utf-8")
    packed = zstd_compress(data, level=level)
    if packed is None:
        raise _bad("cannot compress text with Zstandard")
    return {"base64": b64_encode(packed),
            "bytes_in": len(data), "bytes_out": len(packed)}


def _run_plus_code(text: str,
                   options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.plus_code import decode_plus_code, encode_plus_code

    if not text.strip():
        raise _bad("text must not be empty")
    mode = options.get("mode", "encode")
    if mode not in ("encode", "decode"):
        raise _bad("options.mode must be encode or decode")
    if mode == "decode":
        decoded = decode_plus_code(text.strip())
        if decoded is None:
            raise _bad("text must be a full Plus Code")
        return {"lat": decoded[0], "lng": decoded[1]}
    parts = text.strip().split(",")
    if len(parts) != 2:
        raise _bad("text must be lat,lng")
    try:
        lat, lng = float(parts[0]), float(parts[1])
    except ValueError:
        raise _bad("text must be lat,lng numbers")
    code = encode_plus_code(lat, lng)
    if code is None:
        raise _bad("lat must be -90..90 and lng -180..180")
    return {"plus_code": code, "lat": lat, "lng": lng}


def _run_lunar_calendar(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.lunar_calendar import lunar_to_solar, solar_to_lunar

    if not text.strip():
        raise _bad("text must not be empty")
    mode = options.get("mode", "solar")
    if mode not in ("solar", "lunar"):
        raise _bad("options.mode must be solar or lunar")
    leap = options.get("leap", False)
    if type(leap) is not bool:
        raise _bad("options.leap must be true or false")
    parts = text.strip().split("-")
    if len(parts) != 3:
        raise _bad("text must be YYYY-MM-DD")
    try:
        year, month, day = (int(part) for part in parts)
    except ValueError:
        raise _bad("text must be YYYY-MM-DD numbers")
    if mode == "lunar":
        solar = lunar_to_solar(year, month, day, leap)
        if solar is None:
            raise _bad("lunar date out of range or invalid")
        return {"solar": "%04d-%02d-%02d" % solar,
                "lunar": text.strip(), "leap": leap}
    lunar = solar_to_lunar(year, month, day)
    if lunar is None:
        raise _bad("solar date out of range or invalid")
    return lunar


def _run_lz4_codec(text: str,
                   options: Dict[str, Any]) -> Dict[str, Any]:
    import binascii

    from src.common.lz4_compress import lz4_compress, lz4_decompress
    from src.common.base64_codec import b64_decode, b64_encode

    if not text.strip():
        raise _bad("text must be non-empty")
    mode = options.get("mode", "encode")
    if mode not in ("encode", "decode"):
        raise _bad("options.mode must be encode or decode")
    if mode == "decode":
        try:
            raw = b64_decode(text)
        except (binascii.Error, ValueError):
            raise _bad("text must be valid base64 LZ4")
        out = lz4_decompress(raw, max_output_size=1_000_000)
        if out is None:
            raise _bad("cannot decompress LZ4 payload")
        try:
            return {"text": out.decode("utf-8"), "bytes_in": len(raw),
                    "bytes_out": len(out)}
        except UnicodeDecodeError:
            raise _bad("decompressed payload is not UTF-8 text")
    level = options.get("level", 0)
    if isinstance(level, bool) or not isinstance(level, int) \
            or not 0 <= level <= 12:
        raise _bad("options.level must be an integer 0-12")
    data = text.encode("utf-8")
    packed = lz4_compress(data, level=level)
    if packed is None:
        raise _bad("cannot compress text with LZ4")
    return {"base64": b64_encode(packed),
            "bytes_in": len(data), "bytes_out": len(packed)}


def _run_cjk_spacing(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.cjk_spacing import has_proper_spacing, space_cjk_text

    if not text.strip():
        raise _bad("text must be non-empty")
    mode = options.get("mode", "space")
    if mode != "space":
        raise _bad("options.mode must be space")
    out = space_cjk_text(text)
    if out is None:
        raise _bad("cannot space text (oversized or invalid)")
    return {"text": out, "changed": out != text,
            "proper_spacing": has_proper_spacing(out) is True}


def _run_snappy_codec(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    import binascii

    from src.common.snappy_compress import snappy_compress, snappy_decompress
    from src.common.base64_codec import b64_decode, b64_encode

    if not text.strip():
        raise _bad("text must be non-empty")
    mode = options.get("mode", "encode")
    if mode not in ("encode", "decode"):
        raise _bad("options.mode must be encode or decode")
    if mode == "decode":
        try:
            raw = b64_decode(text)
        except (binascii.Error, ValueError):
            raise _bad("text must be valid base64 Snappy")
        out = snappy_decompress(raw, max_output_size=1_000_000)
        if out is None:
            raise _bad("cannot decompress Snappy payload")
        try:
            return {"text": out.decode("utf-8"), "bytes_in": len(raw),
                    "bytes_out": len(out)}
        except UnicodeDecodeError:
            raise _bad("decompressed payload is not UTF-8 text")
    data = text.encode("utf-8")
    packed = snappy_compress(data)
    if packed is None:
        raise _bad("cannot compress text with Snappy")
    return {"base64": b64_encode(packed),
            "bytes_in": len(data), "bytes_out": len(packed)}


def _run_china_id_check(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.china_id import china_id_info, is_valid_china_id

    if not text.strip():
        raise _bad("text must be non-empty")
    if options:
        raise _bad("china-id-check takes no options")
    __import__("id_validator")  # (absent lib -> honest 503 upstream)
    valid = is_valid_china_id(text)
    if valid is None:
        # Library present but upstream rejected the shape (e.g. X
        # outside the check-bit position): that is an invalid ID.
        valid = False
    return {"valid": valid,
            "info": china_id_info(text) if valid else None}


def _run_dns_name(text: str,
                  options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.dns_name import (
        dns_name_normalize,
        dns_record_type_code,
        dns_record_type_name,
    )

    if not text.strip():
        raise _bad("text must be non-empty")
    if set(options) - {"record_type", "record_code"}:
        raise _bad("dns-name options are record_type or record_code")
    if "record_type" in options and "record_code" in options:
        raise _bad("dns-name takes record_type or record_code, not both")
    __import__("dns")  # (absent lib -> honest 503 upstream)
    normalized = dns_name_normalize(text)
    if normalized is None:
        raise _bad("cannot normalise this DNS name")
    result: Dict[str, Any] = {
        "normalized": normalized,
        "labels": normalized.rstrip(".").split("."),
    }
    if "record_type" in options:
        code = dns_record_type_code(options["record_type"])
        if code is None:
            raise _bad("unknown DNS record type")
        result["record_type"] = dns_record_type_name(code)
        result["record_code"] = code
    elif "record_code" in options:
        name = dns_record_type_name(options["record_code"])
        if name is None:
            raise _bad("unknown DNS record code")
        result["record_type"] = name
        result["record_code"] = options["record_code"]
    return result


def _run_china_workday(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    import datetime

    from src.common.china_workday import china_workday_detail

    if options:
        raise _bad("china-workday takes no options")
    stripped = text.strip()
    if not stripped:
        raise _bad("text must be non-empty")
    try:
        day = datetime.date.fromisoformat(stripped)
    except ValueError:
        raise _bad("text must be a date YYYY-MM-DD")
    __import__("chinese_calendar")  # (absent -> honest 503 upstream)
    detail = china_workday_detail(day)
    if detail is None:
        raise _bad("date outside supported China calendar range")
    return {"date": day.isoformat(), "weekday": day.weekday(), **detail}


def _run_idna_host(text: str,
                   options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.idna_host import (
        has_fake_a_label,
        hostname_has_invisible,
        to_ascii_hostname,
    )

    if options:
        raise _bad("idna-host takes no options")
    stripped = text.strip(" \t")
    if not stripped:
        raise _bad("text must be non-empty")
    __import__("idna")  # (absent -> honest 503 upstream)
    fake = has_fake_a_label(stripped)
    try:
        ascii_host = to_ascii_hostname(stripped)
    except ValueError:
        if not fake:
            raise _bad("text must be a valid hostname")
        ascii_host = None
    return {
        "ascii": ascii_host,
        "is_ascii": stripped.isascii(),
        "fake_a_label": fake,
        "has_invisible": hostname_has_invisible(stripped),
    }


def _run_rtf_to_text(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.rtf_text import rtf_to_plain_text

    if options:
        raise _bad("rtf-to-text takes no options")
    if not text.strip():
        raise _bad("text must be non-empty")
    __import__("striprtf")  # (absent -> honest 503 upstream)
    plain = rtf_to_plain_text(text)
    if plain is None:
        raise _bad("text must be an RTF document")
    return {
        "text": plain,
        "chars": len(plain),
        "lines": plain.count("\n") + 1 if plain else 0,
    }


def _run_json5_parse(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    import json as _json

    from src.common.json5_parse import parse_json5

    if options:
        raise _bad("json5-parse takes no options")
    if not text.strip():
        raise _bad("text must be non-empty")
    __import__("json5")  # (absent -> honest 503 upstream)
    value = parse_json5(text)
    if value is None:
        raise _bad("text must be a valid JSON5 document")
    kinds = {dict: "object", list: "array", str: "string",
             bool: "boolean", int: "number", float: "number"}
    return {
        "value": value,
        "json": _json.dumps(value, ensure_ascii=False, indent=2),
        "type": kinds.get(type(value), "value"),
    }


def _run_html_sanitize(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.html_sanitize import (
        HtmlSanitizeError, clean_html_fragment, escape_html_text,
        strip_html_to_text)

    if set(options) - {"mode"}:
        raise _bad("html-sanitize options only accept mode")
    mode = options.get("mode", "fragment")
    if mode not in ("fragment", "text", "escape"):
        raise _bad("mode must be fragment, text or escape")
    if not text.strip():
        raise _bad("text must be non-empty")
    __import__("nh3")  # (absent -> honest 503 upstream)
    fn = {"fragment": clean_html_fragment,
          "text": strip_html_to_text,
          "escape": escape_html_text}[mode]
    try:
        result = fn(text)
    except HtmlSanitizeError:
        raise _bad("text could not be sanitized as HTML")
    return {"mode": mode, "result": result, "changed": result != text}


def _run_price_extract(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.price_extract import extract_price

    if options:
        raise _bad("price-extract takes no options")
    if not text.strip():
        raise _bad("text must be non-empty")
    __import__("price_parser")  # (absent -> honest 503 upstream)
    result = extract_price(text)
    if result is None:
        raise _bad("no amount with currency found in this text")
    return result


def _run_natural_date(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    from datetime import datetime

    from src.common.date_natural import parse_natural_date

    if set(options) - {"base"}:
        raise _bad("natural-date options only accept base")
    if not text.strip():
        raise _bad("text must be non-empty")
    raw_base = options.get("base")
    if raw_base is None:
        base = datetime.now().astimezone()
    elif isinstance(raw_base, str):
        try:
            base = datetime.fromisoformat(raw_base)
        except ValueError:
            raise _bad("base must be an ISO datetime")
    else:
        raise _bad("base must be an ISO datetime string")
    __import__("dateparser")  # (absent -> honest 503 upstream)
    result = parse_natural_date(text, base=base)
    if result is None:
        raise _bad("no date understood in this text")
    return {"datetime": result.isoformat(),
            "date": result.date().isoformat(),
            "base": base.isoformat()}


def _run_sortable_id(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from datetime import datetime, timezone

    from src.common.sortable_id import (new_sortable_id,
                                        sortable_id_timestamp)

    if set(options) - {"mode"}:
        raise _bad("sortable-id options only accept mode")
    mode = options.get("mode", "generate")
    if mode not in ("generate", "decode"):
        raise _bad("sortable-id mode must be generate or decode")
    stripped = text.strip()
    if not stripped:
        raise _bad("text must be non-empty")
    __import__("ulid")  # (absent -> honest 503 upstream)
    if mode == "decode":
        timestamp = sortable_id_timestamp(stripped)
        if timestamp is None:
            raise _bad("not a canonical ULID")
        return {"id": stripped, "timestamp": timestamp,
                "datetime": datetime.fromtimestamp(
                    timestamp, tz=timezone.utc).isoformat()}
    if stripped.lower() == "now":
        minted = new_sortable_id()
        timestamp = sortable_id_timestamp(minted) if minted else None
    else:
        try:
            timestamp = float(stripped)
        except ValueError:
            raise _bad("text must be a unix timestamp in seconds or now")
        minted = new_sortable_id(timestamp)
        if minted is None:
            raise _bad("timestamp out of ULID range")
        timestamp = sortable_id_timestamp(minted)
    if minted is None or timestamp is None:
        raise _bad("cannot mint ULID for this timestamp")
    return {"id": minted, "timestamp": timestamp,
            "datetime": datetime.fromtimestamp(
                timestamp, tz=timezone.utc).isoformat()}


def _run_fast_fingerprint(text: str,
                          options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.fast_hash import fast_hash64, fast_hash128

    if set(options) - {"seed"}:
        raise _bad("fast-fingerprint options only accept seed")
    seed = options.get("seed", 0)
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise _bad("fast-fingerprint seed must be an integer")
    if not text:
        raise _bad("text must be non-empty")
    __import__("xxhash")  # (absent -> honest 503 upstream)
    hash64 = fast_hash64(text, seed=seed)
    hash128 = fast_hash128(text, seed=seed)
    if hash64 is None or hash128 is None:
        raise _bad("seed out of range")
    return {"hash64": hash64, "hash128": hash128, "seed": seed,
            "bytes": len(text.encode("utf-8"))}


def _run_payment_check(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.payment_id import is_valid_card_number, is_valid_iban

    if set(options) - {"mode"}:
        raise _bad("payment-check options only accept mode")
    mode = options.get("mode", "auto")
    if mode not in ("auto", "iban", "card"):
        raise _bad("payment-check mode must be auto, iban or card")
    stripped = text.strip()
    if not stripped:
        raise _bad("text must be non-empty")
    __import__("validators")  # (absent -> honest 503 upstream)
    if mode == "auto":
        compact = stripped.replace(" ", "").replace("-", "")
        mode = "iban" if compact[:2].isalpha() else "card"
    if mode == "iban":
        return {"kind": "iban", "valid": is_valid_iban(stripped)}
    return {"kind": "card", "valid": is_valid_card_number(stripped)}


def _run_safe_calc(text: str,
                   options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.safe_math import evaluate_math_expression

    if options:
        raise _bad("safe-calc options are not accepted")
    stripped = text.strip()
    if not stripped:
        raise _bad("text must be non-empty")
    if len(stripped) > 500:
        raise _bad("expression too long")
    __import__("simpleeval")  # (absent -> honest 503 upstream)
    try:
        value = evaluate_math_expression(stripped, allow_complex=False)
    except ValueError as exc:
        raise _bad(str(exc)) from exc
    if isinstance(value, float):
        import math

        if not math.isfinite(value):
            raise _bad("result is not finite")
    return {"expression": stripped, "result": value,
            "result_text": repr(value)}


def _run_sorted_list(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.sorted_container import sorted_list

    if set(options) - {"mode"}:
        raise _bad("sorted-list options only accept mode")
    mode = options.get("mode", "text")
    if mode not in ("text", "numeric"):
        raise _bad("sorted-list mode must be text or numeric")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise _bad("text must be non-empty")
    if len(lines) > 10000:
        raise _bad("too many lines")
    __import__("sortedcontainers")  # (absent -> honest 503 upstream)
    if mode == "numeric":
        import math

        values = []
        for line in lines:
            try:
                value = int(line)
            except ValueError:
                try:
                    value = float(line)
                except ValueError:
                    raise _bad("numeric mode needs one number per line")
            if isinstance(value, float) and not math.isfinite(value):
                raise _bad("numeric mode needs finite numbers")
            values.append(value)
    else:
        values = lines
    result = sorted_list(values)
    if result is None:
        raise _bad("cannot sort these items")
    return {"mode": mode, "count": len(result), "sorted": result}


def _run_currency_convert(text: str,
                          options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.currency_convert import convert_currency

    if set(options) - {"from", "to", "date"}:
        raise _bad("currency-convert options only accept from/to/date")
    src = options.get("from")
    dst = options.get("to")
    when = options.get("date")
    if not isinstance(src, str) or not isinstance(dst, str):
        raise _bad("currency-convert needs options.from and options.to")
    if not isinstance(when, str) or not when.strip():
        raise _bad("currency-convert needs options.date (YYYY-MM-DD); "
                   "no-date would masquerade the latest embedded ECB "
                   "rate as current")
    stripped = text.strip()
    if not stripped:
        raise _bad("text must be a non-empty amount")
    try:
        amount = float(stripped)
    except ValueError:
        raise _bad("text must be a number amount")
    import math

    if not math.isfinite(amount) or amount < 0:
        raise _bad("amount must be finite and non-negative")
    __import__("currency_converter")  # (absent -> honest 503 upstream)
    converted = convert_currency(amount, src, dst, when.strip())
    if converted is None:
        raise _bad("cannot convert: unknown currency code or date "
                   "outside ECB rate bounds")
    return {"amount": amount, "from": src.strip().upper(),
            "to": dst.strip().upper(), "date": when.strip(),
            "converted": converted}


def _run_nested_extract(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    import json

    from src.common.nested_extract import extract_path

    if set(options) - {"path"}:
        raise _bad("nested-extract options only accept path")
    path = options.get("path")
    if not isinstance(path, str) or not path.strip():
        raise _bad("nested-extract needs options.path, e.g. items.*.price")
    if not text.strip():
        raise _bad("text must be non-empty JSON")
    try:
        document = json.loads(text)
    except (ValueError, TypeError):
        raise _bad("text is not valid JSON")
    __import__("glom")  # (absent -> honest 503 upstream)
    missing = object()
    value = extract_path(document, path.strip(), default=missing)
    if value is missing:
        raise _bad("path not found in JSON: " + path.strip())
    return {"path": path.strip(), "value": value}


def _run_url_check(text: str,
                   options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.url_parse import UrlParseError, parse_absolute_url

    if options:
        raise _bad("url-check takes no options")
    candidate = text.strip()
    if not candidate:
        raise _bad("text must be a non-empty URL")
    __import__("yarl")  # (absent -> honest 503 upstream)
    try:
        parsed = parse_absolute_url(candidate)
    except UrlParseError as exc:
        raise _bad("invalid URL (" + exc.reason + ")")
    # normalized echoes userinfo verbatim; never hand a pasted
    # password back -- rebuild from judged parts when present.
    normalized = parsed.normalized
    if parsed.has_userinfo:
        normalized = parsed.origin + parsed.path
        if parsed.query_string:
            normalized += "?" + parsed.query_string
        if parsed.has_fragment:
            normalized += "#" + parsed.fragment
    return {
        "normalized": normalized,
        "scheme": parsed.scheme,
        "host": parsed.host,
        "host_ascii": parsed.host_ascii,
        "port": parsed.port,
        "explicit_port": parsed.explicit_port,
        "origin": parsed.origin,
        "path": parsed.path,
        "query_string": parsed.query_string,
        "has_fragment": parsed.has_fragment,
        "fragment": parsed.fragment,
        "has_userinfo": parsed.has_userinfo,
        "is_ip": parsed.is_ip,
    }


def _run_template_render(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.template_render import render_template

    if set(options) - {"context"}:
        raise _bad("template-render options only accept context")
    context = options.get("context", {})
    if not isinstance(context, dict):
        raise _bad("template-render needs options.context as an object "
                   "of placeholder values")
    if not text.strip():
        raise _bad("text must be a non-empty template")
    __import__("jinja2")  # (absent -> honest 503 upstream)
    rendered = render_template(text, context)
    if rendered is None:
        raise _bad("cannot render template: undefined placeholder, "
                   "non-plain context value or sandbox violation")
    return {"text": rendered}


def _run_xml_check(text: str,
                   options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.xml_parse import XmlParseError, parse_xml

    if options:
        raise _bad("xml-check takes no options")
    if not text.strip():
        raise _bad("text must be a non-empty XML document")
    __import__("lxml.etree")  # (absent -> honest 503 upstream)
    try:
        root = parse_xml(text)
    except XmlParseError:
        raise _bad("cannot parse XML: malformed, or DOCTYPE/entity "
                   "rejected by the hardened parser")
    child_tags = [child.tag.rsplit("}", 1)[-1] for child in root
                  if isinstance(child.tag, str)]
    preview = " ".join("".join(root.itertext()).split())[:200]
    return {
        "root_tag": root.tag.rsplit("}", 1)[-1],
        "namespace": (root.tag[1:].split("}", 1)[0]
                      if root.tag.startswith("{") else None),
        "child_tags": child_tags[:50],
        "child_count": len(root),
        "element_count": sum(1 for _ in root.iter()),
        "root_attribute_names": sorted(
            name.rsplit("}", 1)[-1] for name in root.attrib)[:50],
        "text_preview": preview,
    }


def _run_env_check(text: str,
                   options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.env_file import parse_env_text

    if options:
        raise _bad("env-check takes no options")
    if not text.strip():
        raise _bad("text must be non-empty env text")
    __import__("dotenv")  # (absent -> honest 503 upstream)
    keys = sorted(parse_env_text(text))
    if not keys:
        raise _bad("no KEY=value entries found in env text")
    # Keys only: values may be secrets and are never echoed.
    return {"keys": keys[:200], "key_count": len(keys)}


def _run_header_check(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.http_headers import (
        HttpHeadersError, headers_from_mapping_or_pairs)

    if options:
        raise _bad("header-check takes no options")
    pairs = []
    for line in text.splitlines():
        if not line.strip():
            continue
        name, sep, value = line.partition(":")
        if not sep or not name.strip():
            raise _bad("each header line must be 'Name: value'")
        pairs.append((name.strip(), value.strip()))
    if not pairs:
        raise _bad("text must be non-empty header lines")
    __import__("multidict")  # (absent -> honest 503 upstream)
    try:
        headers = headers_from_mapping_or_pairs(pairs)
    except HttpHeadersError as exc:
        raise _bad(str(exc)) from exc
    by_name: Dict[str, list] = {}
    for name, value in headers.items():
        by_name.setdefault(name.lower(), []).append(value)
    # Names only: values may carry tokens and are never echoed.
    return {
        "names": sorted(by_name)[:200],
        "header_count": len(pairs),
        "duplicate_names": sorted(
            n for n, vs in by_name.items() if len(vs) > 1),
        "conflicting_names": sorted(
            n for n, vs in by_name.items() if len(set(vs)) > 1),
    }


def _run_pe_check(text: str,
                  options: Dict[str, Any]) -> Dict[str, Any]:
    import binascii

    from src.common.base64_codec import b64_decode

    from src.common.pe_inspect import inspect_pe

    if options:
        raise _bad("pe-check takes no options")
    compact = "".join(text.split())
    if not compact:
        raise _bad("text must be non-empty base64 of a PE file")
    try:
        raw = b64_decode(compact)
    except (binascii.Error, ValueError) as exc:
        raise _bad("text must be valid base64") from exc
    __import__("pefile")  # (absent -> honest 503 upstream)
    info = inspect_pe(raw)
    if info is None:
        raise _bad("not a parseable Windows PE (.exe/.dll) file")
    return {
        "machine": info.machine,
        "machine_code": info.machine_code,
        "is_dll": info.is_dll,
        "is_64bit": info.is_64bit,
        "timestamp": info.timestamp,
        "sections": list(info.sections),
        "imports": list(info.imports),
    }


def _run_html_date(text: str,
                   options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.html_date import extract_html_date

    if options:
        raise _bad("html-date takes no options")
    if not text.strip():
        raise _bad("text must be non-empty HTML")
    __import__("htmldate")  # (absent -> honest 503 upstream)
    date = extract_html_date(text)
    if date is None:
        raise _bad("no publication date found in HTML")
    return {"date": date}


def _run_font_check(text: str,
                    options: Dict[str, Any]) -> Dict[str, Any]:
    import binascii

    from src.common.base64_codec import b64_decode

    from src.common.font_info import font_info

    if options:
        raise _bad("font-check takes no options")
    compact = "".join(text.split())
    if not compact:
        raise _bad("text must be non-empty base64 of a font file")
    try:
        raw = b64_decode(compact)
    except (binascii.Error, ValueError) as exc:
        raise _bad("text must be valid base64") from exc
    __import__("fontTools")  # (absent -> honest 503 upstream)
    info = font_info(raw)
    if info is None:
        raise _bad("not a parseable font (.ttf/.otf/.woff) file")
    return {**info, "tables": list(info["tables"])}


def _run_tz_lookup(text: str,
                   options: Dict[str, Any]) -> Dict[str, Any]:
    """Lat/lon -> IANA timezone entry (patrol110, tzfpy single exit)."""
    from src.common.tz_lookup import timezone_at

    if options:
        raise _bad("tz-lookup takes no options")
    parts = text.replace(";", ",").split(",")
    if len(parts) != 2:
        raise _bad("text must be 'latitude, longitude'")
    try:
        latitude = float(parts[0].strip())
        longitude = float(parts[1].strip())
    except ValueError as exc:
        raise _bad("latitude/longitude must be numbers") from exc
    __import__("tzfpy")  # (absent -> honest 503 upstream)
    name = timezone_at(latitude, longitude)
    if name is None:
        raise _bad("no timezone found for those coordinates")
    return {"latitude": latitude, "longitude": longitude,
            "timezone": name}


def _run_html_select(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    """Pasted HTML + CSS/XPath selector entry (patrol111)."""
    from src.common.html_select import html_select

    if set(options) - {"selector"}:
        raise _bad("html-select options: only selector")
    selector = options.get("selector")
    if not isinstance(selector, str) or not selector.strip():
        raise _bad("html-select needs options.selector")
    if not text.strip():
        raise _bad("text must be non-empty HTML")
    __import__("parsel")  # (absent -> honest 503 upstream)
    matches = html_select(text, selector)
    if matches is None:
        raise _bad("invalid selector or unparseable HTML")
    return {"selector": selector, "count": len(matches),
            "matches": matches}


def _run_audio_tag_check(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    """Pasted audio base64 metadata entry (patrol112)."""
    import binascii

    from src.common.base64_codec import b64_decode

    from src.common.audio_tag import audio_tag_summary

    if options:
        raise _bad("audio-tag-check takes no options")
    compact = "".join(text.split())
    if not compact:
        raise _bad("text must be non-empty base64 of an audio file")
    try:
        raw = b64_decode(compact)
    except (binascii.Error, ValueError) as exc:
        raise _bad("text must be valid base64") from exc
    __import__("tinytag")  # (absent -> honest 503 upstream)
    summary = audio_tag_summary(raw)
    if summary is None:
        raise _bad("not a parseable audio file")
    return summary


def _run_distro_check(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.os_distro import parse_os_release

    if options:
        raise _bad("distro-check takes no options")
    if not text.strip():
        raise _bad("text must be non-empty os-release content")
    __import__("distro")  # (absent -> honest 503 upstream)
    info = parse_os_release(text)
    if info is None:
        raise _bad("not recognisable os-release content")
    return {
        "id": info["id"],
        "name": info["name"],
        "version": info["version"],
        "like": info["like"],
        "codename": info["codename"],
    }


def _run_email_check(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.email_check import check_email

    if options:
        raise _bad("email-check takes no options")
    if not text.strip():
        raise _bad("text must be a non-empty email address")
    __import__("email_validator")  # (absent -> honest 503 upstream)
    info = check_email(text.strip())
    if info is None:
        raise _bad("not a valid email address")
    return info


def _run_sandbox_check(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.e2b_sandbox import sandbox_status

    if options:
        raise _bad("sandbox-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("sandbox-check text must be: status")
    __import__("e2b")  # (absent -> honest 503 upstream)
    status = sandbox_status()
    if status is None:
        raise _bad("e2b SDK unavailable")
    from src.common.opensandbox_runtime import opensandbox_status
    status["opensandbox"] = opensandbox_status()
    return status


def _run_langfuse_check(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.langfuse_status import langfuse_status

    if options:
        raise _bad("langfuse-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("langfuse-check text must be: status")
    __import__("langfuse")  # (absent -> honest 503 upstream)
    status = langfuse_status()
    if status is None:
        raise _bad("langfuse SDK unavailable")
    return status


def _run_langgraph_check(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.langgraph_status import langgraph_status

    if options:
        raise _bad("langgraph-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("langgraph-check text must be: status")
    return langgraph_status()


def _run_temporal_check(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.temporal_status import temporal_status

    if options:
        raise _bad("temporal-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("temporal-check text must be: status")
    return temporal_status()


def _run_pipecat_check(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.pipecat_status import pipecat_status

    if options:
        raise _bad("pipecat-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("pipecat-check text must be: status")
    return pipecat_status()


def _run_livekit_agents_check(text: str,
                              options: Dict[str, Any]
                              ) -> Dict[str, Any]:
    from src.common.livekit_agents_status import (
        livekit_agents_status)

    if options:
        raise _bad("livekit-agents-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("livekit-agents-check text must be: status")
    return livekit_agents_status()


def _run_sherpa_check(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    from src.voice.sherpa_probe import sherpa_status

    if options:
        raise _bad("sherpa-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("sherpa-check text must be: status")
    return sherpa_status()


def _run_garak_check(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.garak_status import garak_status

    if options:
        raise _bad("garak-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("garak-check text must be: status")
    return garak_status()


def _run_whisper_cpp_check(text: str,
                           options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.whisper_cpp_status import whisper_cpp_status

    if options:
        raise _bad("whisper-cpp-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("whisper-cpp-check text must be: status")
    return whisper_cpp_status()


def _run_opik_check(text: str,
                    options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.opik_status import opik_status

    if options:
        raise _bad("opik-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("opik-check text must be: status")
    return opik_status()


def _run_tauri_check(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.tauri_status import tauri_status

    if options:
        raise _bad("tauri-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("tauri-check text must be: status")
    return tauri_status()


def _run_netbird_check(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.netbird_status import netbird_status

    if options:
        raise _bad("netbird-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("netbird-check text must be: status")
    return netbird_status()


def _run_gws_check(text: str,
                   options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.gws_status import gws_status

    if options:
        raise _bad("gws-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("gws-check text must be: status")
    return gws_status()


def _run_spec_kit_check(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.spec_kit_status import spec_kit_status

    if options:
        raise _bad("spec-kit-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("spec-kit-check text must be: status")
    return spec_kit_status()


def _run_msgspec_check(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.msgspec_status import msgspec_status

    if options:
        raise _bad("msgspec-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("msgspec-check text must be: status")
    return msgspec_status()


def _run_aiofiles_check(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.aiofiles_status import aiofiles_status

    if options:
        raise _bad("aiofiles-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("aiofiles-check text must be: status")
    return aiofiles_status()


def _run_a2ui_check(text: str,
                    options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.a2ui_status import a2ui_status

    if options:
        raise _bad("a2ui-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("a2ui-check text must be: status")
    return a2ui_status()


def _run_ag_ui_check(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.ag_ui_status import ag_ui_status

    if options:
        raise _bad("ag-ui-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("ag-ui-check text must be: status")
    return ag_ui_status()


def _run_assistant_ui_check(text: str,
                            options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.assistant_ui_status import assistant_ui_status

    if options:
        raise _bad("assistant-ui-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("assistant-ui-check text must be: status")
    return assistant_ui_status()


def _run_anarlog_check(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.anarlog_status import anarlog_status

    if options:
        raise _bad("anarlog-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("anarlog-check text must be: status")
    return anarlog_status()


def _run_astryx_check(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.astryx_status import astryx_status

    if options:
        raise _bad("astryx-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("astryx-check text must be: status")
    return astryx_status()


def _run_caddy_check(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.caddy_status import caddy_status

    if options:
        raise _bad("caddy-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("caddy-check text must be: status")
    return caddy_status()


def _run_caveman_check(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.caveman_status import caveman_status

    if options:
        raise _bad("caveman-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("caveman-check text must be: status")
    return caveman_status()


def _run_conductor_check(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.conductor_status import conductor_status

    if options:
        raise _bad("conductor-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("conductor-check text must be: status")
    return conductor_status()


def _run_excalidraw_check(text: str,
                          options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.excalidraw_status import excalidraw_status

    if options:
        raise _bad("excalidraw-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("excalidraw-check text must be: status")
    return excalidraw_status()


def _run_geopy_check(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.geopy_status import geopy_status

    if options:
        raise _bad("geopy-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("geopy-check text must be: status")
    return geopy_status()


def _run_google_skills_check(text: str,
                             options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.google_skills_status import google_skills_status

    if options:
        raise _bad("google-skills-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("google-skills-check text must be: status")
    return google_skills_status()


def _run_home_assistant_check(text: str,
                              options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.home_assistant_status import home_assistant_status

    if options:
        raise _bad("home-assistant-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("home-assistant-check text must be: status")
    return home_assistant_status()


def _run_last30days_check(text: str,
                          options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.last30days_status import last30days_status

    if options:
        raise _bad("last30days-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("last30days-check text must be: status")
    return last30days_status()


def _run_leaflet_check(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.leaflet_status import leaflet_status

    if options:
        raise _bad("leaflet-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("leaflet-check text must be: status")
    return leaflet_status()


def _run_loguru_check(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.loguru_status import loguru_status

    if options:
        raise _bad("loguru-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("loguru-check text must be: status")
    return loguru_status()


def _run_mermaid_check(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.mermaid_status import mermaid_status

    if options:
        raise _bad("mermaid-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("mermaid-check text must be: status")
    return mermaid_status()


def _run_miniskydive_check(text: str,
                           options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.miniskydive_status import miniskydive_status

    if options:
        raise _bad("miniskydive-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("miniskydive-check text must be: status")
    return miniskydive_status()


def _run_obsidian_skills_check(text: str,
                               options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.obsidian_skills_status import (
        obsidian_skills_status)

    if options:
        raise _bad("obsidian-skills-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("obsidian-skills-check text must be: status")
    return obsidian_skills_status()


def _run_open_code_review_check(text: str,
                                options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.open_code_review_status import (
        open_code_review_status)

    if options:
        raise _bad("open-code-review-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("open-code-review-check text must be: status")
    return open_code_review_status()


def _run_pansalegrand_check(text: str,
                            options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.pansalegrand_status import pansalegrand_status

    if options:
        raise _bad("pansalegrand-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("pansalegrand-check text must be: status")
    return pansalegrand_status()


def _run_pendulum_check(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.pendulum_status import pendulum_status

    if options:
        raise _bad("pendulum-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("pendulum-check text must be: status")
    return pendulum_status()


def _run_pyinstrument_check(text: str,
                            options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.pyinstrument_status import (
        pyinstrument_status)

    if options:
        raise _bad("pyinstrument-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("pyinstrument-check text must be: status")
    return pyinstrument_status()


def _run_textual_check(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.textual_status import textual_status

    if options:
        raise _bad("textual-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("textual-check text must be: status")
    return textual_status()


def _run_watchdog_check(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.watchdog_status import watchdog_status

    if options:
        raise _bad("watchdog-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("watchdog-check text must be: status")
    return watchdog_status()


def _run_xmltodict_check(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.xmltodict_status import xmltodict_status

    if options:
        raise _bad("xmltodict-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("xmltodict-check text must be: status")
    return xmltodict_status()


def _run_stitch_skills_check(text: str,
                             options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.stitch_skills_status import stitch_skills_status

    if options:
        raise _bad("stitch-skills-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("stitch-skills-check text must be: status")
    return stitch_skills_status()


def _run_security_audit_skill_check(text: str,
                                    options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.security_audit_skill_status import (
        security_audit_skill_status)

    if options:
        raise _bad("security-audit-skill-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("security-audit-skill-check text must be: status")
    return security_audit_skill_status()


def _run_uptime_kuma_check(text: str,
                           options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.uptime_kuma_status import uptime_kuma_status

    if options:
        raise _bad("uptime-kuma-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("uptime-kuma-check text must be: status")
    return uptime_kuma_status()


def _run_utm_check(text: str,
                   options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.utm_status import utm_status

    if options:
        raise _bad("utm-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("utm-check text must be: status")
    return utm_status()


def _run_webcolors_check(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.webcolors_status import webcolors_status

    if options:
        raise _bad("webcolors-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("webcolors-check text must be: status")
    return webcolors_status()


def _run_livekit_check(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.livekit_status import livekit_status

    if options:
        raise _bad("livekit-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("livekit-check text must be: status")
    return livekit_status()


def _run_promptfoo_check(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.promptfoo_status import (
        promptfoo_status, run_promptfoo_suite)

    if options:
        raise _bad("promptfoo-check takes no options")
    verb = text.strip().lower()
    if verb == "status":
        return promptfoo_status()
    if verb == "run":
        # Fixed in-repo deterministic suite only (echo, no model):
        # no caller config/target/provider is accepted.
        return run_promptfoo_suite()
    raise _bad("promptfoo-check text must be: status or run")


def _run_context7_check(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.context7_status import (
        context7_status, probe_context7_mcp)

    if options:
        raise _bad("context7-check takes no options")
    verb = text.strip().lower()
    if verb == "status":
        return context7_status()
    if verb == "probe":
        # Local stdio handshake only: no API key, no docs query,
        # no caller library/query is accepted.
        return probe_context7_mcp()
    raise _bad("context7-check text must be: status or probe")


def _run_graphiti_check(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.graphiti_status import (
        graphiti_status, run_graphiti_fixture)

    if options:
        raise _bad("graphiti-check takes no options")
    verb = text.strip().lower()
    if verb == "status":
        return graphiti_status()
    if verb == "run":
        # Isolated temporary graph only: no caller fact/space is
        # accepted, production memory is never touched.
        return run_graphiti_fixture()
    raise _bad("graphiti-check text must be: status or run")


def _run_hindsight_check(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.hindsight_status import (
        hindsight_status, probe_hindsight)

    if options:
        raise _bad("hindsight-check takes no options")
    verb = text.strip().lower()
    if verb == "status":
        return hindsight_status()
    if verb == "probe":
        # Owner-configured server /version only: no caller URL,
        # no memory read or written, key never echoed.
        return probe_hindsight()
    raise _bad("hindsight-check text must be: status or probe")


def _run_scrapling_check(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.scrapling_status import scrapling_status

    if options:
        raise _bad("scrapling-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("scrapling-check text must be: status")
    return scrapling_status()


def _run_qdrant_check(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.qdrant_status import qdrant_status

    if options:
        raise _bad("qdrant-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("qdrant-check text must be: status")
    return qdrant_status()


def _run_paddleocr_check(text: str,
                         options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.paddleocr_status import paddleocr_status

    if options:
        raise _bad("paddleocr-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("paddleocr-check text must be: status")
    return paddleocr_status()


def _run_funasr_check(text: str,
                      options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.funasr_status import funasr_status

    if options:
        raise _bad("funasr-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("funasr-check text must be: status")
    return funasr_status()


def _run_lightrag_check(text: str,
                        options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.lightrag_status import lightrag_status

    if options:
        raise _bad("lightrag-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("lightrag-check text must be: status")
    return lightrag_status()


def _run_litellm_check(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.litellm_status import litellm_status

    if options:
        raise _bad("litellm-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("litellm-check text must be: status")
    return litellm_status()


def _run_ragflow_check(text: str,
                       options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.ragflow_status import ragflow_status

    if options:
        raise _bad("ragflow-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("ragflow-check text must be: status")
    return ragflow_status()


def _run_browser_use_check(text: str,
                           options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.browser_use_status import browser_use_status

    if options:
        raise _bad("browser-use-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("browser-use-check text must be: status")
    return browser_use_status()


def _run_rea_check(text: str,
                   options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.rea_status import rea_boundary_check, rea_status

    mode = text.strip().lower()
    if mode == "status":
        if options:
            raise _bad("rea-check status takes no options")
        return rea_status()
    if mode != "check":
        raise _bad("rea-check text must be: status or check")
    if set(options) - {"ownership", "purpose", "approved"}:
        raise _bad("rea-check options: ownership/purpose/approved")
    return rea_boundary_check(options.get("ownership"),
                              options.get("purpose"),
                              options.get("approved"))


def _run_docling_doc(text: str,
                     options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.docling_doc import docling_markdown

    if options:
        raise _bad("docling-doc takes no options")
    if not text.strip():
        raise _bad("docling-doc text must be DoclingDocument JSON")
    __import__("docling_core")  # (absent -> honest 503 upstream)
    out = docling_markdown(text)
    if out is None:
        raise _bad("not a valid DoclingDocument JSON")
    return out


def _run_cua_check(text: str,
                   options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.cua_status import cua_status

    if options:
        raise _bad("cua-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("cua-check text must be: status")
    return cua_status()


def _run_chrome_devtools_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.chrome_devtools_mcp import chrome_devtools_status

    if options:
        raise _bad("chrome-devtools-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("chrome-devtools-check text must be: status")
    return chrome_devtools_status()


def _run_github_mcp_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.github_mcp_status import github_mcp_status

    if options:
        raise _bad("github-mcp-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("github-mcp-check text must be: status")
    return github_mcp_status()


def _run_keycloak_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.keycloak_status import keycloak_status

    if options:
        raise _bad("keycloak-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("keycloak-check text must be: status")
    return keycloak_status()


def _run_infisical_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.infisical_status import infisical_status

    if options:
        raise _bad("infisical-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("infisical-check text must be: status")
    return infisical_status()


def _run_ntfy_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.ntfy_status import ntfy_status

    if options:
        raise _bad("ntfy-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("ntfy-check text must be: status")
    return ntfy_status()


def _run_valkey_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.valkey_status import valkey_status

    if options:
        raise _bad("valkey-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("valkey-check text must be: status")
    return valkey_status()


def _run_gitleaks_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.gitleaks_status import gitleaks_status

    if options:
        raise _bad("gitleaks-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("gitleaks-check text must be: status")
    return gitleaks_status()


def _run_trivy_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.trivy_status import trivy_status

    if options:
        raise _bad("trivy-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("trivy-check text must be: status")
    return trivy_status()


def _run_restic_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.restic_status import restic_status

    if options:
        raise _bad("restic-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("restic-check text must be: status")
    return restic_status()


def _run_polars_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.polars_status import polars_status

    if options:
        raise _bad("polars-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("polars-check text must be: status")
    return polars_status()


def _run_duckdb_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.analytics_query import duckdb_status

    if options:
        raise _bad("duckdb-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("duckdb-check text must be: status")
    return duckdb_status()


def _run_voxcpm_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.voxcpm_tts_status import voxcpm_tts_status

    if options:
        raise _bad("voxcpm-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("voxcpm-check text must be: status")
    return voxcpm_tts_status()


def _run_presidio_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.presidio_pii import presidio_status

    if options:
        raise _bad("presidio-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("presidio-check text must be: status")
    return presidio_status()


def _run_opensandbox_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.opensandbox_runtime import opensandbox_status

    if options:
        raise _bad("opensandbox-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("opensandbox-check text must be: status")
    return opensandbox_status()


def _run_invokeai_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.invokeai_status import invokeai_status

    if options:
        raise _bad("invokeai-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("invokeai-check text must be: status")
    return invokeai_status()


def _run_activepieces_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.activepieces_platform_status import activepieces_platform_status

    if options:
        raise _bad("activepieces-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("activepieces-check text must be: status")
    return activepieces_platform_status()


def _run_pi_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.pi_harness_status import pi_harness_status

    if options:
        raise _bad("pi-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("pi-check text must be: status")
    return pi_harness_status()


def _run_feishu_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.feishu_cli_status import feishu_cli_status

    if options:
        raise _bad("feishu-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("feishu-check text must be: status")
    return feishu_cli_status()


def _run_channels_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.chat_channels_status import chat_channels_status

    if options:
        raise _bad("channels-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("channels-check text must be: status")
    return chat_channels_status()


def _run_hyperframes_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.hyperframes_status import (
        hyperframes_status, validate_composition)

    if options:
        raise _bad("hyperframes-check takes no options")
    if not text.strip():
        raise _bad("hyperframes-check text must not be empty")
    if text.strip().lower() == "status":
        return hyperframes_status()
    result = validate_composition(text)
    if not result["available"]:
        raise HTTPException(status_code=503,
                            detail=result["note"])
    return result


def _run_five_pages_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.five_pages_hot import five_pages_status

    if options:
        raise _bad("five-pages-check takes no options")
    __import__("hindsight_client")  # (absent -> honest 503)
    return five_pages_status()


def _run_doc_to_markdown(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    import binascii

    from src.common.base64_codec import b64_decode

    from src.common.markdown_convert import (
        MARKDOWN_FORMATS, convert_to_markdown)

    if set(options) != {"format"}:
        raise _bad("doc-to-markdown takes options.format only")
    fmt = options["format"]
    if fmt not in MARKDOWN_FORMATS:
        raise _bad("format must be one of " + "/".join(MARKDOWN_FORMATS))
    compact = "".join(text.split())
    if not compact:
        raise _bad("text must be non-empty base64 of a document")
    try:
        raw = b64_decode(compact)
    except (binascii.Error, ValueError) as exc:
        raise _bad("text must be valid base64") from exc
    __import__("markitdown")  # (absent -> honest 503 upstream)
    markdown = convert_to_markdown(raw, fmt)
    if markdown is None:
        raise _bad("not a parseable " + str(fmt) + " document")
    return {"format": fmt, "markdown": markdown,
            "chars": len(markdown)}


def _run_cosine_similarity(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    import math

    from src.common.cosine import cosine_similarity

    if options:
        raise _bad("cosine-similarity takes no options")
    lines = [line.strip() for line in text.strip().splitlines()
             if line.strip()]
    if len(lines) != 2:
        raise _bad("text must be exactly two vector lines")
    vectors = []
    for line in lines:
        try:
            vector = [float(token)
                      for token in line.replace(",", " ").split()]
        except ValueError:
            raise _bad("vectors must be numbers only") from None
        if (not vector or len(vector) > 10000
                or not all(math.isfinite(v) for v in vector)
                or all(v == 0.0 for v in vector)):
            raise _bad("vectors must be finite and non-zero")
        vectors.append(vector)
    if len(vectors[0]) != len(vectors[1]):
        raise _bad("vectors must have the same dimensions")
    __import__("numpy")  # (absent -> honest 503 upstream)
    return {"similarity": cosine_similarity(vectors[0], vectors[1]),
            "dimensions": len(vectors[0])}


def _run_disk_cache_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    import json
    import tempfile

    from src.common.disk_cache import DiskCacheStore

    if options:
        raise _bad("disk-cache-check takes no options")
    if not text.strip():
        raise _bad("text must be a non-empty JSON object")
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise _bad("text must be valid JSON") from exc
    if not isinstance(data, dict) or not data:
        raise _bad("text must be a non-empty JSON object")
    __import__("diskcache")  # (absent -> honest 503 upstream)
    with tempfile.TemporaryDirectory() as tmp:
        store = DiskCacheStore(tmp)
        if store is None:
            raise _bad("disk cache unavailable")
        try:
            ok = store.set("entry", data) and store.get("entry") == data
            deleted = store.delete("entry")
        finally:
            store.close()
    return {
        "roundtrip_ok": bool(ok and deleted),
        "key_count": len(data),
        "keys": sorted(data)[:200],
    }


def _run_path_glob_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Relative path vs protected glob patterns (wiring74, wcmatch)."""
    import json
    import re

    from src.common.path_glob import protected_path_match

    if options:
        raise _bad("path-glob-check takes no options")
    try:
        payload = json.loads(text)
    except (TypeError, ValueError) as exc:
        raise _bad("text must be JSON with path/patterns") from exc
    if not isinstance(payload, dict) or set(payload) != {"path", "patterns"}:
        raise _bad("text must be JSON with path/patterns")
    path, patterns = payload["path"], payload["patterns"]
    if (not isinstance(path, str) or not path.strip()
            or path.strip().startswith(("/", "\\", "~"))
            or re.match(r"[A-Za-z]:", path.strip())):
        raise _bad("path must be a non-empty relative path")
    if (not isinstance(patterns, list) or not patterns
            or any(not isinstance(pat, str) or not pat.strip()
                   for pat in patterns)):
        raise _bad("patterns must be a non-empty list of strings")
    __import__("wcmatch")  # (absent -> honest 503 upstream)
    return {"path": path, "patterns": len(patterns),
            "protected": protected_path_match(path, patterns)}


def _run_oid_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.asn1_der import DerError, encode_oid
    from src.common.base64_codec import b64_encode

    if options:
        raise _bad("oid-check takes no options")
    oid = text.strip()
    if not oid:
        raise _bad("text must be a non-empty OID")
    __import__("pyasn1")  # (absent -> honest 503 upstream)
    try:
        der = encode_oid(oid)
    except DerError as exc:
        raise _bad(str(exc)) from exc
    return {
        "oid": oid,
        "arcs": [int(part) for part in oid.split(".")],
        "der_hex": der.hex(),
        "der_base64": b64_encode(der),
        "byte_length": len(der),
    }


def _run_http_response_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Raw HTTP/1.1 response -> status/header names/body size (wiring148).

    h11 single exit src.common.http11_framing had no daily entry;
    header values and body never echoed (may carry tokens).
    """
    from src.common.http11_framing import (
        Http11Exchange,
        Http11FramingError,
    )

    if options:
        raise _bad("http-response-check takes no options")
    if not text.strip():
        raise _bad("text must be a raw HTTP/1.1 response")
    __import__("h11")  # (absent -> honest 503 upstream)
    raw = text.replace("\r\n", "\n").replace("\n", "\r\n")
    exchange = Http11Exchange(
        "GET", "/", [("Host", "localhost"),
                     ("Content-Length", "0")], b"",
        max_body_bytes=1_000_000)
    try:
        response = exchange.feed(raw.encode("latin-1", "strict"))
        if response is None:
            response = exchange.feed_eof()
    except (Http11FramingError, UnicodeEncodeError):
        raise _bad("not a valid complete HTTP/1.1 response") from None
    return {"status": response.status,
            "header_names": sorted(response.headers),
            "body_bytes": len(response.body)}


def _run_cdp_method_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.cdp_protocol import check_cdp_method

    if options:
        raise _bad("cdp-method-check takes no options")
    __import__("cdp_use")  # (absent -> honest 503 upstream)
    result = check_cdp_method(text.strip())
    if result is None:
        raise _bad("not a known CDP Domain.method name")
    return result


def _run_platform_dirs_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    import sys

    from src.common.platform_dirs import (
        legacy_user_data_bases, user_data_base)

    if options:
        raise _bad("platform-dirs-check takes no options")
    app = text.strip()
    if (not app or len(app) > 128 or app in DOT_SEGMENTS
            or "/" in app or "\\" in app or "\x00" in app):
        raise _bad("text must be a single app name, e.g. Jarvis")
    __import__("platformdirs")  # (absent -> honest 503 upstream)
    base = user_data_base()
    return {
        "app": app,
        "platform": sys.platform,
        "user_data_base": str(base),
        "app_data_dir": str(base / app),
        "legacy_user_data_bases": [
            str(path) for path in legacy_user_data_bases()],
    }


def _run_instance_lock_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    import tempfile
    from pathlib import Path

    from src.common.instance_lock import InstanceLock, InstanceLockBusy

    if options:
        raise _bad("instance-lock-check takes no options")
    name = text.strip()
    if (not name or len(name) > 64 or name in DOT_SEGMENTS
            or "/" in name or "\\" in name or "\x00" in name):
        raise _bad("text must be a single lock name, e.g. jarvis")
    __import__("portalocker")  # (absent -> honest 503 upstream)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            first = InstanceLock(Path(tmp), name=name)
        except ValueError:
            raise _bad("text must be a single lock name, e.g. jarvis")
        first.acquire()
        try:
            second = InstanceLock(Path(tmp), name=name)
            try:
                second.acquire()
            except InstanceLockBusy:
                blocked = True
            else:
                second.release()
                blocked = False
        finally:
            first.release()
        released = first.probe() is None
    return {"name": name, "acquired": True,
            "second_blocked": blocked, "released": released}


def _run_json_codec_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.json_codec import dumps_json, engine_info, loads_json

    if options:
        raise _bad("json-codec-check takes no options")
    raw = text.strip()
    if not raw or len(raw) > 100000:
        raise _bad("text must be one JSON value up to 100000 chars")
    __import__("pydantic_core")  # (absent -> honest 503 upstream)
    try:
        value = loads_json(raw)
    except Exception:
        raise _bad("text is not valid JSON")
    compact = dumps_json(value)
    types = {dict: "object", list: "array", str: "string",
             bool: "boolean", int: "number", float: "number",
             type(None): "null"}
    info = engine_info()
    return {"value_type": types.get(type(value), "unknown"),
            "input_bytes": len(raw.encode("utf-8")),
            "compact_bytes": len(compact.encode("utf-8")),
            "roundtrip_ok": loads_json(compact) == value,
            "serialize_engine": info["serialize_engine"],
            "parse_engine": info["parse_engine"]}


def _run_rate_limit_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.rate_counting import RateCounter, RateCountingError

    if set(options) - {"limit", "window_seconds", "hits"}:
        raise _bad("rate-limit-check options only accept "
                   "limit/window_seconds/hits")
    key = text.strip()
    limit = options.get("limit", 3)
    window = options.get("window_seconds", 60)
    hits = options.get("hits", 5)
    if (isinstance(limit, bool) or not isinstance(limit, int)
            or not 1 <= limit <= 1000000):
        raise _bad("limit must be an int between 1 and 1000000")
    if (isinstance(hits, bool) or not isinstance(hits, int)
            or not 1 <= hits <= 10000):
        raise _bad("hits must be an int between 1 and 10000")
    if (isinstance(window, bool)
            or not isinstance(window, (int, float))
            or not 0 < window <= 86400):
        raise _bad("window_seconds must be a number in (0, 86400]")
    __import__("limits")  # (absent -> honest 503 upstream)
    counter = RateCounter(namespace="text-tools-check")
    allowed = 0
    remaining = float(limit)
    try:
        for _ in range(hits):
            hit = counter.hit_moving(key, limit=limit,
                                     window_seconds=float(window))
            allowed += 1 if hit.allowed else 0
            remaining = hit.remaining
    except RateCountingError:
        raise _bad("text must be a bounded single-line rate-limit name")
    return {"key": key, "limit": limit, "window_seconds": window,
            "hits": hits, "allowed": allowed,
            "blocked": hits - allowed, "remaining": remaining}


def _run_dot_path_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Supplier JSON + dot path -> found/value (wiring149).

    jsonpointer single exit src.common.dot_path had no daily entry;
    present null (found True) is distinguished from missing
    (found False), literal '/'/'~' keys resolve literally.
    """
    import json

    from src.common.dot_path import MISSING, resolve_dot_path

    if set(options) - {"path"}:
        raise _bad("dot-path-check options only accept path")
    path = options.get("path")
    if not isinstance(path, str) or not path.strip():
        raise _bad("dot-path-check needs options.path, e.g. items.0.price")
    if not text.strip():
        raise _bad("text must be non-empty JSON")
    try:
        document = json.loads(text)
    except (ValueError, TypeError):
        raise _bad("text is not valid JSON") from None
    __import__("jsonpointer")  # (absent -> honest 503 upstream)
    value = resolve_dot_path(document, path.strip(),
                             allow_sequence=True)
    if value is MISSING:
        return {"path": path.strip(), "found": False, "value": None}
    return {"path": path.strip(), "found": True, "value": value}


def _run_keyring_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """OS keychain backend status only (wiring75, keyring)."""
    from src.common.os_keyring import os_keyring_status

    if options:
        raise _bad("keyring-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("keyring-check only accepts: status")
    return os_keyring_status()


def _run_fake_data(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.fake_data import fake_people

    if set(options) - {"count", "locale"}:
        raise _bad("fake-data options only accept count/locale")
    raw = text.strip()
    try:
        seed = int(raw)
    except ValueError:
        raise _bad("text must be an integer seed, e.g. 42") from None
    __import__("faker")  # (absent -> honest 503 upstream)
    out = fake_people(seed=seed, count=options.get("count", 3),
                      locale=options.get("locale", "en_US"))
    if out is None:
        raise _bad("seed/count/locale invalid: count 1-20, locale "
                   "one of en_US/en_GB/zh_CN/zh_TW/ja_JP/ko_KR/"
                   "id_ID/vi_VN/th_TH/de_DE/fr_FR")
    return out


def _run_trash_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """OS trash backend status only (wiring76, send2trash)."""
    from src.common.os_trash import os_trash_status

    if options:
        raise _bad("trash-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("trash-check only accepts: status")
    return os_trash_status()


def _run_circuit_breaker_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.circuit_breaking import BreakerCore, BreakerUnavailable

    if set(options) - {"fail_max", "failures"}:
        raise _bad("circuit-breaker-check options only accept "
                   "fail_max/failures")
    name = text.strip()
    fail_max = options.get("fail_max", 3)
    failures = options.get("failures", 5)
    if (isinstance(fail_max, bool) or not isinstance(fail_max, int)
            or not 1 <= fail_max <= 1000):
        raise _bad("fail_max must be an int between 1 and 1000")
    if (isinstance(failures, bool) or not isinstance(failures, int)
            or not 1 <= failures <= 10000):
        raise _bad("failures must be an int between 1 and 10000")
    __import__("pybreaker")  # (absent -> honest 503 upstream)
    try:
        breaker = BreakerCore(fail_max=fail_max, reset_timeout=30.0,
                              name=name)
    except ValueError:
        raise _bad("text must be a bounded single-line breaker name")
    executed = rejected = 0

    def _fail() -> None:
        raise ValueError("simulated failure")

    for _ in range(failures):
        try:
            breaker.call(_fail)
        except BreakerUnavailable:
            rejected += 1
        except ValueError:
            executed += 1
    return {"name": name, "fail_max": fail_max, "failures": failures,
            "executed": executed, "rejected": rejected,
            "state": breaker.state,
            "fail_counter": breaker.fail_counter,
            "can_execute": breaker.can_execute()}


def _run_lru_cache_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Key sequence + capacity -> LRU hits/evicted (wiring150).

    cachetools was declared/locked with zero src import and no
    daily entry; single exit src.common.lru_cache simulates on an
    isolated cache, no real cache is touched.
    """
    from src.common.lru_cache import simulate_lru

    if set(options) - {"capacity"}:
        raise _bad("lru-cache-check options only accept capacity")
    if "capacity" not in options:
        raise _bad("lru-cache-check needs options.capacity, e.g. 2")
    if not text.strip():
        raise _bad("text must be a comma-separated key sequence")
    __import__("cachetools")  # (absent -> honest 503 upstream)
    result = simulate_lru(text.split(","), options.get("capacity"))
    if result is None:
        raise _bad("need bounded keys and capacity in 1..1000")
    return result


def _run_ttl_cache_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Keys + ttl/advance -> alive/expired (face1 entry debt).

    Face1 swapped BoundedTtlDict storage to cachetools.TTLCache
    but Hughes had no clickable surface for that chain (QG P2-3).
    This runs the same BoundedTtlDict on an isolated fake clock:
    write keys at t=0, advance, report who survived. No real
    adapter cache is touched; absent cachetools is honest 503
    upstream, never a hand-rolled fallback.
    """
    __import__("cachetools")  # (absent -> honest 503 upstream)
    from src.common.ttl_cache import BoundedTtlDict

    if set(options) != {"ttl_seconds", "advance_seconds",
                        "max_entries"}:
        raise _bad("ttl-cache-check needs options ttl_seconds, "
                   "advance_seconds, max_entries")
    ttl = options["ttl_seconds"]
    advance = options["advance_seconds"]
    max_entries = options["max_entries"]
    if type(ttl) not in (int, float) or not 0 < ttl <= 86400:
        raise _bad("ttl_seconds must be a number in (0,86400]")
    if type(advance) not in (int, float) \
            or not 0 <= advance <= 86400:
        raise _bad("advance_seconds must be a number in [0,86400]")
    if type(max_entries) is not int or not 1 <= max_entries <= 1000:
        raise _bad("max_entries must be an int in 1..1000")
    keys = [k.strip() for k in text.split(",")]
    if not 1 <= len(keys) <= 100 or any(
            not k or len(k) > 64 for k in keys):
        raise _bad("text must be 1..100 comma-separated keys, "
                   "each 1..64 chars")
    now = [0.0]
    cache = BoundedTtlDict(ttl_seconds=float(ttl),
                           max_entries=max_entries,
                           clock=lambda: now[0])
    for key in keys:
        cache[key] = key
    present_before = list(cache.keys())
    now[0] = float(advance)
    alive = list(cache.keys())
    return {"engine": "cachetools.TTLCache via BoundedTtlDict",
            "ttl_seconds": ttl, "advance_seconds": advance,
            "max_entries": max_entries, "sequence": keys,
            "present_before_advance": present_before,
            "alive_after_advance": alive,
            "gone_after_advance": [k for k in present_before
                                   if k not in alive]}


def _run_fulltext_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Full-text engine status only (patrol-entry-wiring10, tantivy)."""
    from src.common.fulltext_search import tantivy_status

    if options:
        raise _bad("fulltext-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("fulltext-check only accepts: status")
    return tantivy_status()


def _run_psutil_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Host metrics sampler status only (wiring77, psutil)."""
    from src.common.system_metrics import system_metrics_status

    if options:
        raise _bad("psutil-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("psutil-check only accepts: status")
    return system_metrics_status()


def _run_latex_mathml(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """LaTeX math -> MathML (patrol-entry-wiring11, latex2mathml).

    latex2mathml was a docling-core transitive dependency with
    zero src import and no daily entry; single exit
    src.common.latex_mathml converts, garbage fails closed.
    """
    from src.common.latex_mathml import convert_latex_to_mathml

    if options:
        raise _bad("latex-mathml takes no options")
    __import__("latex2mathml")  # (absent -> honest 503 upstream)
    mathml = convert_latex_to_mathml(text)
    if mathml is None:
        raise _bad("need a bounded valid LaTeX math expression, "
                   "e.g. x^2 + \\frac{1}{2}")
    return {"mathml": mathml, "chars": len(mathml)}


def _run_qr_generate(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Text/URL -> QR SVG via segno single exit (wiring151).

    segno was declared/locked for the TOTP setup QR only, with no
    daily entry; src.common.qr_generate is the general exit.
    """
    from src.common.qr_generate import make_qr

    if set(options) - {"error"}:
        raise _bad("qr-generate options only accept error")
    if not text.strip():
        raise _bad("text must be the QR content, e.g. a URL")
    __import__("segno")  # (absent -> honest 503 upstream)
    result = make_qr(text, options.get("error", "m"))
    if result is None:
        raise _bad("need text up to 2000 chars and error in l/m/q/h")
    return result


def _run_icalendar_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """iCalendar engine status only (wiring78, icalendar)."""
    from src.common.icalendar_status import icalendar_status

    if options:
        raise _bad("icalendar-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("icalendar-check only accepts: status")
    return icalendar_status()


def _run_cron_next(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Cron next-fire times only (wiring79, croniter)."""
    from src.common.cron_next import cron_next_fires

    if set(options) - {"base", "count"}:
        raise _bad("cron-next options: base, count")
    result = cron_next_fires(text, options.get("base"),
                             options.get("count", 5))
    if result is None:
        raise _bad("invalid cron expression, base or count")
    return result


def _run_html_to_markdown(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Pasted HTML -> Markdown (patrol-entry-wiring12, markdownify).

    markdownify was a markitdown transitive dependency with
    zero src import and no daily entry; single exit
    src.common.html_markdown converts, garbage fails closed.
    Document files stay doc-to-markdown (MarkItDown).
    """
    from src.common.html_markdown import convert_html_to_markdown

    if options:
        raise _bad("html-to-markdown takes no options")
    __import__("markdownify")  # (absent -> honest 503 upstream)
    markdown = convert_html_to_markdown(text)
    if markdown is None:
        raise _bad("need bounded HTML with tags, "
                   "e.g. <h1>标题</h1><p>正文</p>")
    return {"markdown": markdown, "chars": len(markdown)}


def _run_toml_edit(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """TOML config edit, comments kept (patrol-entry-wiring13).

    tomlkit was a context-compression extra dependency with
    zero src import and no daily entry; single exit
    src.common.toml_edit edits, garbage fails closed.
    YAML config editing stays yaml-edit (ruamel.yaml).
    """
    from src.common.toml_edit import edit_toml_value

    if set(options) != {"keys", "value"}:
        raise _bad("toml-edit needs options.keys and options.value")
    __import__("tomlkit")  # (absent -> honest 503 upstream)
    result = edit_toml_value(text, options["keys"], options["value"])
    if result is None:
        raise _bad("cannot edit this TOML at that key path")
    return {"toml": result}


def _run_mongo_uri_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.mongo_uri import mongo_uri_check

    if options:
        raise _bad("mongo-uri-check takes no options")
    __import__("pymongo")  # (absent -> honest 503 upstream)
    out = mongo_uri_check(text)
    if out is None:
        raise _bad("not a valid mongodb:// or mongodb+srv:// URI")
    return out


def _run_postgres_dsn_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.postgres_dsn import postgres_dsn_check

    if options:
        raise _bad("postgres-dsn-check takes no options")
    __import__("asyncpg")  # (absent -> honest 503 upstream)
    out = postgres_dsn_check(text)
    if out is None:
        raise _bad("not a valid postgresql:// DSN")
    return out


def _run_amqp_url_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.amqp_url import amqp_url_check

    if options:
        raise _bad("amqp-url-check takes no options")
    __import__("pika")  # (absent -> honest 503 upstream)
    out = amqp_url_check(text)
    if out is None:
        raise _bad("not a valid amqp:// or amqps:// URL")
    return out


def _run_freefall_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.freefall_status import freefall_status

    if options:
        raise _bad("freefall-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("freefall-check text must be: status")
    return freefall_status()


def _run_openclaw_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.openclaw_status import openclaw_status

    if options:
        raise _bad("openclaw-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("openclaw-check text must be: status")
    return openclaw_status()


def _run_hermes_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.hermes_status import hermes_status

    if options:
        raise _bad("hermes-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("hermes-check text must be: status")
    return hermes_status()


def _run_opencode_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.opencode_status import opencode_status

    if options:
        raise _bad("opencode-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("opencode-check text must be: status")
    return opencode_status()


def _run_orca_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.orca_status import orca_status

    if options:
        raise _bad("orca-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("orca-check text must be: status")
    return orca_status()


def _run_deepseek_harness_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.deepseek_harness_status import (
        deepseek_harness_status)

    if options:
        raise _bad("deepseek-harness-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("deepseek-harness-check text must be: status")
    return deepseek_harness_status()


def _run_goose_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.goose_status import goose_status

    if options:
        raise _bad("goose-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("goose-check text must be: status")
    return goose_status()


def _run_t3code_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.t3code_status import t3code_status

    if options:
        raise _bad("t3code-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("t3code-check text must be: status")
    return t3code_status()


def _run_paperclip_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.paperclip_status import paperclip_status

    if options:
        raise _bad("paperclip-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("paperclip-check text must be: status")
    return paperclip_status()


def _run_rakazo_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.rakazo_status import rakazo_status

    if options:
        raise _bad("rakazo-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("rakazo-check text must be: status")
    return rakazo_status()


def _run_ortools_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.ortools_status import ortools_status

    if options:
        raise _bad("ortools-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("ortools-check text must be: status")
    return ortools_status()


def _run_agent_reach_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.agent_reach_status import agent_reach_status

    if options:
        raise _bad("agent-reach-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("agent-reach-check text must be: status")
    return agent_reach_status()


def _run_horizon_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.horizon_status import horizon_status

    if options:
        raise _bad("horizon-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("horizon-check text must be: status")
    return horizon_status()


def _run_deno_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.deno_status import deno_status

    if options:
        raise _bad("deno-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("deno-check text must be: status")
    return deno_status()


def _run_ruff_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.ruff_status import ruff_status

    if options:
        raise _bad("ruff-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("ruff-check text must be: status")
    return ruff_status()


def _run_uv_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.uv_status import uv_status

    if options:
        raise _bad("uv-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("uv-check text must be: status")
    return uv_status()


def _run_vite_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.vite_status import vite_status

    if options:
        raise _bad("vite-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("vite-check text must be: status")
    return vite_status()


def _run_oxc_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.oxc_status import oxc_status

    if options:
        raise _bad("oxc-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("oxc-check text must be: status")
    return oxc_status()


def _run_esbuild_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.esbuild_status import esbuild_status

    if options:
        raise _bad("esbuild-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("esbuild-check text must be: status")
    return esbuild_status()


def _run_rolldown_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.rolldown_status import rolldown_status

    if options:
        raise _bad("rolldown-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("rolldown-check text must be: status")
    return rolldown_status()


def _run_three_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.three_status import three_status

    if options:
        raise _bad("three-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("three-check text must be: status")
    return three_status()


def _run_r3f_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.r3f_status import r3f_status

    if options:
        raise _bad("r3f-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("r3f-check text must be: status")
    return r3f_status()


def _run_biome_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.biome_status import biome_status

    if options:
        raise _bad("biome-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("biome-check text must be: status")
    return biome_status()


def _run_ty_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.ty_status import ty_status

    if options:
        raise _bad("ty-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("ty-check text must be: status")
    return ty_status()


def _run_vllm_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.vllm_status import vllm_status

    if options:
        raise _bad("vllm-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("vllm-check text must be: status")
    return vllm_status()


def _run_ollama_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.ollama_status import ollama_status

    if options:
        raise _bad("ollama-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("ollama-check text must be: status")
    return ollama_status()


def _run_llama_cpp_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.llama_cpp_status import llama_cpp_status

    if options:
        raise _bad("llama-cpp-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("llama-cpp-check text must be: status")
    return llama_cpp_status()


def _run_comfyui_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.comfyui_status import comfyui_status

    if options:
        raise _bad("comfyui-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("comfyui-check text must be: status")
    return comfyui_status()


def _run_openmausbot_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.openmausbot_status import openmausbot_status

    if options:
        raise _bad("openmausbot-check takes no options")
    if text.strip().lower() != "status":
        raise _bad("openmausbot-check text must be: status")
    return openmausbot_status()


def _run_kafka_bootstrap_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.kafka_bootstrap import kafka_bootstrap_check

    if options:
        raise _bad("kafka-bootstrap-check takes no options")
    __import__("kafka")  # (absent -> honest 503 upstream)
    out = kafka_bootstrap_check(text)
    if out is None:
        raise _bad("not a valid Kafka bootstrap servers list")
    return out


def _run_nats_url_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.nats_url import nats_url_check

    if options:
        raise _bad("nats-url-check takes no options")
    __import__("nats")  # (absent -> honest 503 upstream)
    out = nats_url_check(text)
    if out is None:
        raise _bad("not a valid NATS server URL list")
    return out


def _run_faststream_spec_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.faststream_spec import (
        faststream_spec_check)

    if options:
        raise _bad("faststream-spec-check takes no options")
    __import__("faststream")  # (absent -> honest 503)
    out = faststream_spec_check(text)
    if out is None:
        raise _bad("not a valid NATS subject list")
    return out


def _run_minio_endpoint_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.minio_endpoint import minio_endpoint_check

    if options:
        raise _bad("minio-endpoint-check takes no options")
    __import__("minio")  # (absent -> honest 503)
    out = minio_endpoint_check(text)
    if out is None:
        raise _bad("not a valid S3 endpoint list")
    return out


def _run_chart_spec(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.chart_spec import chart_spec

    if set(options) - {"x", "y", "mark"}:
        raise _bad("chart-spec options are x/y/mark only")
    __import__("altair")  # (absent -> honest 503 upstream)
    import json as _json

    try:
        rows = _json.loads(text)
    except Exception:
        raise _bad("not a JSON array of data rows")
    out = chart_spec(rows, options.get("x"), options.get("y"),
                     options.get("mark", "bar"))
    if out is None:
        raise _bad("not valid chart rows/fields/mark")
    return out


def _run_diff_summary(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Unified diff summary, counts only (patrol-entry-wiring14).

    unidiff already parses patches in src.documents.patch_job
    but had no daily entry; single exit
    src.common.diff_summary summarises, body lines never
    echoed, garbage fails closed.
    """
    from src.common.diff_summary import summarize_patch

    if options:
        raise _bad("diff-summary takes no options")
    __import__("unidiff")  # (absent -> honest 503 upstream)
    result = summarize_patch(text)
    if result is None:
        raise _bad("not a unified diff with hunks")
    return result


def _run_feed_parse(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """RSS/Atom feed summary, paste-in only (patrol-entry-wiring15).

    feedparser already parses feeds in src.ai.rss_monitor and
    src.documents.feeds_job but had no daily entry; single
    exit src.common.feed_parse summarises the pasted XML,
    never fetches, garbage fails closed.
    """
    from src.common.feed_parse import parse_feed

    if options:
        raise _bad("feed-parse takes no options")
    __import__("feedparser")  # (absent -> honest 503 upstream)
    result = parse_feed(text)
    if result is None:
        raise _bad("not an RSS/Atom feed with entries")
    return result


def _run_hosts_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Hosts-text entries only (wiring80, python-hosts).

    python-hosts is the declared hosts parsing authority with no
    daily entry; single exit src.common.hosts_summary lists
    address/hostname entries, comments never echoed, nothing
    written to any system hosts file.
    """
    from src.common.hosts_summary import summarize_hosts

    if options:
        raise _bad("hosts-check takes no options")
    __import__("python_hosts")  # (absent -> honest 503)
    result = summarize_hosts(text)
    if result is None:
        raise _bad("not valid hosts text")
    return result


def _run_bib_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """BibTeX entries only (wiring81, bibtexparser).

    bibtexparser is the declared BibTeX parsing authority with no
    daily entry; single exit src.common.bib_summary lists
    key/type/title/year/field-names, author/DOI values never echo.
    """
    from src.common.bib_summary import summarize_bib

    if options:
        raise _bad("bib-check takes no options")
    __import__("bibtexparser")  # (absent -> honest 503)
    result = summarize_bib(text)
    if result is None:
        raise _bad("not valid BibTeX with entries")
    return result


def _run_ris_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """RIS records only (wiring82, rispy).

    rispy is the declared RIS parsing authority with no daily
    entry; single exit src.common.ris_summary lists
    type/title/year/field-names, author/DOI values never echo.
    """
    from src.common.ris_summary import summarize_ris

    if options:
        raise _bad("ris-check takes no options")
    __import__("rispy")  # (absent -> honest 503)
    result = summarize_ris(text)
    if result is None:
        raise _bad("not valid RIS with records")
    return result


def _run_enw_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """EndNote tagged records only (wiring83, bibliography-io).

    bibliography-io is the declared EndNote parsing authority
    with no daily entry; single exit src.common.enw_summary
    lists type/title/year/field-tags, author/DOI never echo.
    """
    from src.common.enw_summary import summarize_enw

    if options:
        raise _bad("enw-check takes no options")
    __import__("bibliography_io")  # (absent -> honest 503)
    result = summarize_enw(text)
    if result is None:
        raise _bad("not valid EndNote tagged records")
    return result


def _run_ged_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """GEDCOM record counts only (wiring84, gedcom7).

    gedcom7 is the declared GEDCOM parsing authority with no
    daily entry; single exit src.common.ged_summary counts
    individual/family/source records, names/dates never echo.
    """
    from src.common.ged_summary import summarize_ged

    if options:
        raise _bad("ged-check takes no options")
    __import__("gedcom7")  # (absent -> honest 503)
    result = summarize_ged(text)
    if result is None:
        raise _bad("not valid GEDCOM records")
    return result


def _run_json_schema(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """JSON Schema validation, paste-in only (wiring16).

    jsonschema already validates the dual-engine IPC contract
    but had no daily entry; single exit
    src.common.json_schema_check validates the pasted JSON
    against options.schema, remote $ref never fetched, bad
    JSON/schema fails closed, invalid payload is a result.
    """
    from src.common.json_schema_check import validate_json_schema

    if set(options) != {"schema"}:
        raise _bad("json-schema needs exactly options.schema")
    __import__("jsonschema")  # (absent -> honest 503)
    result = validate_json_schema(text, options["schema"])
    if result is None:
        raise _bad("not valid JSON or JSON Schema")
    return result


def _run_ipynb_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Notebook counts only (wiring17, nbformat).

    nbformat is the declared notebook parsing authority with no
    daily entry; single exit src.common.ipynb_summary counts
    cells/outputs, source/output/metadata values never echo.
    """
    from src.common.ipynb_summary import summarize_ipynb

    if options:
        raise _bad("ipynb-check takes no options")
    __import__("nbformat")  # (absent -> honest 503)
    result = summarize_ipynb(text)
    if result is None:
        raise _bad("not a valid Jupyter notebook")
    return result


def _run_geojson_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """GeoJSON counts only (wiring18, geojson).

    geojson is the declared GeoJSON parsing authority with no
    daily entry; single exit src.common.geojson_summary counts
    features/geometries, coordinates/property values never echo.
    """
    from src.common.geojson_summary import summarize_geojson

    if options:
        raise _bad("geojson-check takes no options")
    __import__("geojson")  # (absent -> honest 503)
    result = summarize_geojson(text)
    if result is None:
        raise _bad("not valid GeoJSON")
    return result


def _run_vcard_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """vCard field names/counts only (wiring19, vobject).

    vobject is the declared vCard parsing authority with no daily
    entry; single exit src.common.vcard_summary lists field
    names/counts, personal values never echo.
    """
    from src.common.vcard_summary import summarize_vcard

    if options:
        raise _bad("vcard-check takes no options")
    __import__("vobject")  # (absent -> honest 503)
    result = summarize_vcard(text)
    if result is None:
        raise _bad("not valid vCard with named cards")
    return result


def _run_org_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Org counts/presence only (wiring20, orgparse).

    orgparse is the declared Org-mode parsing authority with no
    daily entry; single exit src.common.org_summary counts
    headlines/TODO/schedules, headline text/tags/dates never echo.
    """
    from src.common.org_summary import summarize_org

    if options:
        raise _bad("org-check takes no options")
    __import__("orgparse")  # (absent -> honest 503)
    result = summarize_org(text)
    if result is None:
        raise _bad("not valid Org text with headlines")
    return result


def _run_nbib_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """MEDLINE entry counts only (wiring85, biopython).

    biopython is the declared .nbib parsing authority with no
    daily entry; single exit src.common.nbib_summary counts
    entries/journal/review, authors/PMID/DOI never echo.
    """
    from src.common.nbib_summary import summarize_nbib

    if options:
        raise _bad("nbib-check takes no options")
    __import__("Bio")  # (absent -> honest 503)
    result = summarize_nbib(text)
    if result is None:
        raise _bad("not valid MEDLINE records")
    return result


def _run_mediawiki_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """MediaWiki counts/presence only (wiring21, mwparserfromhell).

    mwparserfromhell is the declared MediaWiki parsing authority
    with no daily entry; single exit src.common.mediawiki_summary
    counts headings/links/templates, heading/link text never echo.
    """
    from src.common.mediawiki_summary import summarize_mediawiki

    if options:
        raise _bad("mediawiki-check takes no options")
    __import__("mwparserfromhell")  # (absent -> honest 503)
    result = summarize_mediawiki(text)
    if result is None:
        raise _bad("not valid MediaWiki text with headings")
    return result


def _run_gpx_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """GPX point/track counts only (wiring86, lxml).

    lxml via src.common.xml_parse is the declared GPX parsing
    authority with no daily entry; single exit
    src.common.gpx_summary counts points/tracks, names and
    coordinates never echo.
    """
    from src.common.gpx_summary import summarize_gpx

    if options:
        raise _bad("gpx-check takes no options")
    __import__("lxml")  # (absent -> honest 503)
    result = summarize_gpx(text)
    if result is None:
        raise _bad("not valid GPX with points")
    return result


def _run_kml_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """KML placemark/folder/coordinate counts only (wiring87, lxml).

    lxml via src.common.xml_parse is the declared KML parsing
    authority with no daily entry; single exit
    src.common.kml_summary counts placemarks/folders/coordinates,
    names and coordinates never echo.
    """
    from src.common.kml_summary import summarize_kml

    if options:
        raise _bad("kml-check takes no options")
    __import__("lxml")  # (absent -> honest 503)
    result = summarize_kml(text)
    if result is None:
        raise _bad("not valid KML with placemarks")
    return result


def _run_gemtext_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Gemtext counts only (wiring22, gemtext).

    gemtext is the declared Gemtext parsing authority with no
    daily entry; single exit src.common.gemtext_summary counts
    headings/links/lists/quotes, heading/link text never echo.
    """
    from src.common.gemtext_summary import summarize_gemtext

    if options:
        raise _bad("gemtext-check takes no options")
    __import__("gemtext")  # (absent -> honest 503)
    result = summarize_gemtext(text)
    if result is None:
        raise _bad("not valid Gemtext with headings or links")
    return result


def _run_fountain_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Fountain counts only (wiring23, fountain-parser).

    fountain-parser is the declared Fountain parsing authority with
    no daily entry; single exit src.common.fountain_summary counts
    scenes/characters/dialogue, title/dialogue text never echo.
    """
    from src.common.fountain_summary import summarize_fountain

    if options:
        raise _bad("fountain-check takes no options")
    __import__("fountain_parser")  # (absent -> honest 503)
    result = summarize_fountain(text)
    if result is None:
        raise _bad("not valid Fountain with scene headings")
    return result


def _run_opml_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """OPML counts only (wiring24, lxml via xml_parse).

    OPML subscription outlines parse through the existing xml_parse
    single exit (see opml_job) with no daily entry; single exit
    src.common.opml_summary counts outlines/feeds/folders, titles
    and URLs never echo.
    """
    from src.common.opml_summary import summarize_opml

    if options:
        raise _bad("opml-check takes no options")
    __import__("lxml")  # (absent -> honest 503)
    result = summarize_opml(text)
    if result is None:
        raise _bad("not valid OPML with feed outlines")
    return result


def _run_tcx_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """TCX activity/lap/trackpoint counts only (wiring88, lxml).

    lxml via src.common.xml_parse is the declared TCX parsing
    authority with no daily entry; single exit
    src.common.tcx_summary counts activities/laps/trackpoints,
    heart-rate values, coordinates and timestamps never echo.
    """
    from src.common.tcx_summary import summarize_tcx

    if options:
        raise _bad("tcx-check takes no options")
    __import__("lxml")  # (absent -> honest 503)
    result = summarize_tcx(text)
    if result is None:
        raise _bad("not valid TCX with activities and trackpoints")
    return result


def _run_osm_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """OSM node/way/relation counts only (wiring89, lxml).

    lxml via src.common.xml_parse is the declared OSM parsing
    authority with no daily entry; single exit
    src.common.osm_summary counts nodes/ways/relations/tags,
    coordinates, tag values and usernames never echo.
    """
    from src.common.osm_summary import summarize_osm

    if options:
        raise _bad("osm-check takes no options")
    __import__("lxml")  # (absent -> honest 503)
    result = summarize_osm(text)
    if result is None:
        raise _bad("not valid OSM with nodes, ways or relations")
    return result


def _run_textile_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Textile structure counts only (wiring25, textile).

    textile is the declared Textile parsing authority (textile_job)
    with no daily entry; single exit src.common.textile_summary
    counts headings/paragraphs/lists/tables/links/images, heading
    and body text never echo.
    """
    from src.common.textile_summary import summarize_textile

    if options:
        raise _bad("textile-check takes no options")
    __import__("textile")  # (absent -> honest 503)
    result = summarize_textile(text)
    if result is None:
        raise _bad("not valid Textile markup")
    return result


def _run_musicxml_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """MusicXML part/measure/note counts only (wiring90, lxml).

    lxml via src.common.xml_parse is the declared MusicXML parsing
    authority with no daily entry; single exit
    src.common.musicxml_summary counts parts/measures/notes,
    titles, part names, lyrics and pitches never echo.
    """
    from src.common.musicxml_summary import summarize_musicxml

    if options:
        raise _bad("musicxml-check takes no options")
    __import__("lxml")  # (absent -> honest 503)
    result = summarize_musicxml(text)
    if result is None:
        raise _bad("not valid MusicXML with parts")
    return result


def _run_creole_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """WikiCreole structure counts only (wiring26, creoleparser).

    creoleparser is the declared WikiCreole parsing authority
    (creole_job) with no daily entry; single exit
    src.common.creole_summary counts headings/lists/tables/links/
    images, heading and body text never echo.
    """
    from src.common.creole_summary import summarize_creole

    if options:
        raise _bad("creole-check takes no options")
    __import__("creoleparser")  # (absent -> honest 503)
    result = summarize_creole(text)
    if result is None:
        raise _bad("not valid WikiCreole markup with headings")
    return result


def _run_tex_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """LaTeX structure counts only (wiring27, pylatexenc).

    pylatexenc is the declared LaTeX parsing authority (tex_job)
    with no daily entry; single exit src.common.tex_summary counts
    sections/figures/tables/equations/citations, titles, headings
    and body text never echo.
    """
    from src.common.tex_summary import summarize_tex

    if options:
        raise _bad("tex-check takes no options")
    __import__("pylatexenc")  # (absent -> honest 503)
    result = summarize_tex(text)
    if result is None:
        raise _bad("not valid LaTeX document")
    return result


def _run_svg_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """SVG shape/text/image/link counts only (wiring91, svgelements).

    svgelements is the declared SVG parsing authority with no
    daily entry; single exit src.common.svg_summary counts
    shapes/texts/images/links, titles, text and hrefs never echo.
    """
    from src.common.svg_summary import summarize_svg

    if options:
        raise _bad("svg-check takes no options")
    __import__("svgelements")  # (absent -> honest 503)
    result = summarize_svg(text)
    if result is None:
        raise _bad("not valid SVG with shapes")
    return result


def _run_adoc_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """AsciiDoc structure counts only (wiring28, all2md).

    all2md is the declared AsciiDoc parsing authority (adoc_job)
    with no daily entry; single exit src.common.adoc_summary
    counts titles/sections/lists/tables/links/images, headings,
    link targets and body text never echo.
    """
    from src.common.adoc_summary import summarize_adoc

    if options:
        raise _bad("adoc-check takes no options")
    __import__("all2md")  # (absent -> honest 503)
    result = summarize_adoc(text)
    if result is None:
        raise _bad("not valid AsciiDoc with headings")
    return result


def _run_rst_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """RST structure counts only (wiring92, docutils).

    docutils is the declared RST parsing authority (rst_job)
    with no daily entry; single exit src.common.rst_summary
    counts title/sections/directives/lists/tables/code/links/
    images, heading text, targets and body never echo.
    """
    from src.common.rst_summary import summarize_rst

    if options:
        raise _bad("rst-check takes no options")
    __import__("docutils")  # (absent -> honest 503)
    result = summarize_rst(text)
    if result is None:
        raise _bad("not valid reStructuredText document")
    return result


def _run_pod_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Perl POD structure counts only (wiring29, tree-sitter-pod).

    tree-sitter-pod is the declared POD parsing authority
    (pod_job) with no daily entry; single exit
    src.common.pod_summary counts heads/items/overs/begins/fors/
    links/bold/code, heading, link and body text never echo.
    """
    from src.common.pod_summary import summarize_pod

    if options:
        raise _bad("pod-check takes no options")
    __import__("tree_sitter_pod")  # (absent -> honest 503)
    result = summarize_pod(text)
    if result is None:
        raise _bad("not valid Perl POD with headings")
    return result


def _run_markdown_check(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """Markdown structure counts only (wiring93, markdown-it-py).

    markdown-it-py is the declared Markdown structure authority
    (markdown_structure/markdown_job) with no daily entry; single
    exit src.common.markdown_summary counts titles/sections/lists/
    tables/code/links/images/blockquotes, heading text, targets
    and body never echo.
    """
    from src.common.markdown_summary import summarize_markdown

    if options:
        raise _bad("markdown-check takes no options")
    __import__("markdown_it")  # (absent -> honest 503)
    result = summarize_markdown(text)
    if result is None:
        raise _bad("not valid Markdown with structure")
    return result


_RUNNERS: Dict[str, Callable[[str, Dict[str, Any]], Dict[str, Any]]] = {
    "language-detect": _run_language_detect,
    "emoji-list": _run_emoji_list,
    "kana-convert": _run_kana_convert,
    "cron-describe": _run_cron_describe,
    "grapheme-split": _run_grapheme_split,
    "code-highlight": _run_code_highlight,
    "css-parse": _run_css_parse,
    "slug-text": _run_slug_text,
    "pinyin-convert": _run_pinyin_convert,
    "fuzzy-match": _run_fuzzy_match,
    "text-repair": _run_text_repair,
    "english-inflect": _run_english_inflect,
    "phonetic-code": _run_phonetic_code,
    "natural-sort": _run_natural_sort,
    "safe-filename": _run_safe_filename,
    "duration-parse": _run_duration_parse,
    "human-format": _run_human_format,
    "keyword-extract": _run_keyword_extract,
    "template-extract": _run_template_extract,
    "json-query": _run_json_query,
    "domain-split": _run_domain_split,
    "base58-codec": _run_base58_codec,
    "language-tag": _run_language_tag,
    "sql-summary": _run_sql_summary,
    "hijri-calendar": _run_hijri_calendar,
    "css-color": _run_css_color,
    "geo-distance": _run_geo_distance,
    "utm-convert": _run_utm_convert,
    "sun-times": _run_sun_times,
    "holiday-calendar": _run_holiday_calendar,
    "locale-format": _run_locale_format,
    "word-stem": _run_word_stem,
    "unit-convert": _run_unit_convert,
    "data-diff": _run_data_diff,
    "phone-parse": _run_phone_parse,
    "yaml-edit": _run_yaml_edit,
    "zh-segment": _run_zh_segment,
    "display-width": _run_display_width,
    "barcode-generate": _run_barcode_generate,
    "ordered-unique": _run_ordered_unique,
    "jsonl-codec": _run_jsonl_codec,
    "frozen-mapping": _run_frozen_mapping,
    "dead-code-scan": _run_dead_code_scan,
    "file-type-sniff": _run_file_type_sniff,
    "graph-path": _run_graph_path,
    "cbor-codec": _run_cbor_codec,
    "code-complexity": _run_code_complexity,
    "json-patch": _run_json_patch,
    "grammar-parse": _run_grammar_parse,
    "brotli-codec": _run_brotli_codec,
    "semver-compare": _run_semver_compare,
    "interval-overlap": _run_interval_overlap,
    "sql-transpile": _run_sql_transpile,
    "brace-expand": _run_brace_expand,
    "short-id": _run_short_id,
    "poly-solve": _run_poly_solve,
    "msgpack-codec": _run_msgpack_codec,
    "chinese-numerals": _run_chinese_numerals,
    "chinese-script": _run_chinese_script,
    "zstd-codec": _run_zstd_codec,
    "plus-code": _run_plus_code,
    "lunar-calendar": _run_lunar_calendar,
    "lz4-codec": _run_lz4_codec,
    "cjk-spacing": _run_cjk_spacing,
    "snappy-codec": _run_snappy_codec,
    "china-id-check": _run_china_id_check,
    "dns-name": _run_dns_name,
    "china-workday": _run_china_workday,
    "idna-host": _run_idna_host,
    "rtf-to-text": _run_rtf_to_text,
    "json5-parse": _run_json5_parse,
    "html-sanitize": _run_html_sanitize,
    "price-extract": _run_price_extract,
    "natural-date": _run_natural_date,
    "sortable-id": _run_sortable_id,
    "fast-fingerprint": _run_fast_fingerprint,
    "payment-check": _run_payment_check,
    "safe-calc": _run_safe_calc,
    "sorted-list": _run_sorted_list,
    "currency-convert": _run_currency_convert,
    "nested-extract": _run_nested_extract,
    "url-check": _run_url_check,
    "template-render": _run_template_render,
    "xml-check": _run_xml_check,
    "env-check": _run_env_check,
    "header-check": _run_header_check,
    "pe-check": _run_pe_check,
    "html-date": _run_html_date,
    "sandbox-check": _run_sandbox_check,
    "langfuse-check": _run_langfuse_check,
    "langgraph-check": _run_langgraph_check,
    "temporal-check": _run_temporal_check,
    "pipecat-check": _run_pipecat_check,
    "livekit-agents-check": _run_livekit_agents_check,
    "docling-doc": _run_docling_doc,
    "sherpa-check": _run_sherpa_check,
    "garak-check": _run_garak_check,
    "whisper-cpp-check": _run_whisper_cpp_check,
    "opik-check": _run_opik_check,
    "tauri-check": _run_tauri_check,
    "netbird-check": _run_netbird_check,
    "gws-check": _run_gws_check,
    "spec-kit-check": _run_spec_kit_check,
    "msgspec-check": _run_msgspec_check,
    "aiofiles-check": _run_aiofiles_check,
    "a2ui-check": _run_a2ui_check,
    "ag-ui-check": _run_ag_ui_check,
    "assistant-ui-check": _run_assistant_ui_check,
    "anarlog-check": _run_anarlog_check,
    "astryx-check": _run_astryx_check,
    "caddy-check": _run_caddy_check,
    "caveman-check": _run_caveman_check,
    "conductor-check": _run_conductor_check,
    "excalidraw-check": _run_excalidraw_check,
    "geopy-check": _run_geopy_check,
    "google-skills-check": _run_google_skills_check,
    "home-assistant-check": _run_home_assistant_check,
    "last30days-check": _run_last30days_check,
    "leaflet-check": _run_leaflet_check,
    "loguru-check": _run_loguru_check,
    "mermaid-check": _run_mermaid_check,
    "miniskydive-check": _run_miniskydive_check,
    "obsidian-skills-check": _run_obsidian_skills_check,
    "open-code-review-check": _run_open_code_review_check,
    "pansalegrand-check": _run_pansalegrand_check,
    "pendulum-check": _run_pendulum_check,
    "pyinstrument-check": _run_pyinstrument_check,
    "textual-check": _run_textual_check,
    "watchdog-check": _run_watchdog_check,
    "xmltodict-check": _run_xmltodict_check,
    "stitch-skills-check": _run_stitch_skills_check,
    "security-audit-skill-check": _run_security_audit_skill_check,
    "uptime-kuma-check": _run_uptime_kuma_check,
    "utm-check": _run_utm_check,
    "webcolors-check": _run_webcolors_check,
    "livekit-check": _run_livekit_check,
    "promptfoo-check": _run_promptfoo_check,
    "context7-check": _run_context7_check,
    "graphiti-check": _run_graphiti_check,
    "hindsight-check": _run_hindsight_check,
    "scrapling-check": _run_scrapling_check,
    "qdrant-check": _run_qdrant_check,
    "paddleocr-check": _run_paddleocr_check,
    "funasr-check": _run_funasr_check,
    "lightrag-check": _run_lightrag_check,
    "litellm-check": _run_litellm_check,
    "ragflow-check": _run_ragflow_check,
    "browser-use-check": _run_browser_use_check,
    "rea-check": _run_rea_check,
    "font-check": _run_font_check,
    "distro-check": _run_distro_check,
    "tz-lookup": _run_tz_lookup,
    "html-select": _run_html_select,
    "audio-tag-check": _run_audio_tag_check,
    "email-check": _run_email_check,
    "five-pages-check": _run_five_pages_check,
    "doc-to-markdown": _run_doc_to_markdown,
    "cosine-similarity": _run_cosine_similarity,
    "disk-cache-check": _run_disk_cache_check,
    "path-glob-check": _run_path_glob_check,
    "oid-check": _run_oid_check,
    "http-response-check": _run_http_response_check,
    "cdp-method-check": _run_cdp_method_check,
    "cua-check": _run_cua_check,
    "chrome-devtools-check": _run_chrome_devtools_check,
    "github-mcp-check": _run_github_mcp_check,
    "keycloak-check": _run_keycloak_check,
    "infisical-check": _run_infisical_check,
    "ntfy-check": _run_ntfy_check,
    "valkey-check": _run_valkey_check,
    "gitleaks-check": _run_gitleaks_check,
    "trivy-check": _run_trivy_check,
    "restic-check": _run_restic_check,
    "polars-check": _run_polars_check,
    "duckdb-check": _run_duckdb_check,
    "voxcpm-check": _run_voxcpm_check,
    "presidio-check": _run_presidio_check,
    "opensandbox-check": _run_opensandbox_check,
    "invokeai-check": _run_invokeai_check,
    "activepieces-check": _run_activepieces_check,
    "pi-check": _run_pi_check,
    "feishu-check": _run_feishu_check,
    "channels-check": _run_channels_check,
    "hyperframes-check": _run_hyperframes_check,
    "platform-dirs-check": _run_platform_dirs_check,
    "instance-lock-check": _run_instance_lock_check,
    "json-codec-check": _run_json_codec_check,
    "rate-limit-check": _run_rate_limit_check,
    "dot-path-check": _run_dot_path_check,
    "keyring-check": _run_keyring_check,
    "circuit-breaker-check": _run_circuit_breaker_check,
    "lru-cache-check": _run_lru_cache_check,
    "ttl-cache-check": _run_ttl_cache_check,
    "trash-check": _run_trash_check,
    "fulltext-check": _run_fulltext_check,
    "fake-data": _run_fake_data,
    "mongo-uri-check": _run_mongo_uri_check,
    "postgres-dsn-check": _run_postgres_dsn_check,
    "chart-spec": _run_chart_spec,
    "amqp-url-check": _run_amqp_url_check,
    "freefall-check": _run_freefall_check,
    "openclaw-check": _run_openclaw_check,
    "hermes-check": _run_hermes_check,
    "opencode-check": _run_opencode_check,
    "orca-check": _run_orca_check,
    "deepseek-harness-check": _run_deepseek_harness_check,
    "goose-check": _run_goose_check,
    "t3code-check": _run_t3code_check,
    "paperclip-check": _run_paperclip_check,
    "rakazo-check": _run_rakazo_check,
    "ortools-check": _run_ortools_check,
    "biome-check": _run_biome_check,
    "ty-check": _run_ty_check,
    "vllm-check": _run_vllm_check,
    "ollama-check": _run_ollama_check,
    "llama-cpp-check": _run_llama_cpp_check,
    "comfyui-check": _run_comfyui_check,
    "agent-reach-check": _run_agent_reach_check,
    "horizon-check": _run_horizon_check,
    "deno-check": _run_deno_check,
    "ruff-check": _run_ruff_check,
    "uv-check": _run_uv_check,
    "vite-check": _run_vite_check,
    "oxc-check": _run_oxc_check,
    "esbuild-check": _run_esbuild_check,
    "rolldown-check": _run_rolldown_check,
    "three-check": _run_three_check,
    "r3f-check": _run_r3f_check,
    "openmausbot-check": _run_openmausbot_check,
    "kafka-bootstrap-check": _run_kafka_bootstrap_check,
    "nats-url-check": _run_nats_url_check,
    "faststream-spec-check": _run_faststream_spec_check,
    "minio-endpoint-check": _run_minio_endpoint_check,
    "psutil-check": _run_psutil_check,
    "latex-mathml": _run_latex_mathml,
    "qr-generate": _run_qr_generate,
    "icalendar-check": _run_icalendar_check,
    "html-to-markdown": _run_html_to_markdown,
    "cron-next": _run_cron_next,
    "toml-edit": _run_toml_edit,
    "diff-summary": _run_diff_summary,
    "feed-parse": _run_feed_parse,
    "hosts-check": _run_hosts_check,
    "json-schema": _run_json_schema,
    "bib-check": _run_bib_check,
    "ipynb-check": _run_ipynb_check,
    "ris-check": _run_ris_check,
    "enw-check": _run_enw_check,
    "ged-check": _run_ged_check,
    "geojson-check": _run_geojson_check,
    "vcard-check": _run_vcard_check,
    "org-check": _run_org_check,
    "nbib-check": _run_nbib_check,
    "mediawiki-check": _run_mediawiki_check,
    "gpx-check": _run_gpx_check,
    "kml-check": _run_kml_check,
    "gemtext-check": _run_gemtext_check,
    "fountain-check": _run_fountain_check,
    "opml-check": _run_opml_check,
    "tcx-check": _run_tcx_check,
    "osm-check": _run_osm_check,
    "textile-check": _run_textile_check,
    "musicxml-check": _run_musicxml_check,
    "creole-check": _run_creole_check,
    "tex-check": _run_tex_check,
    "svg-check": _run_svg_check,
    "adoc-check": _run_adoc_check,
    "rst-check": _run_rst_check,
    "pod-check": _run_pod_check,
    "markdown-check": _run_markdown_check,
}


@router.get("/catalog")
def get_catalog() -> Dict[str, Any]:
    tools = []
    for tool_id, title, library, licence in _CATALOG:
        tools.append({
            "id": tool_id,
            "title": title,
            "library": library,
            "licence": licence,
            "api_connected": tool_id in _RUNNERS,
            "frontend_connected": tool_id in _RUNNERS,
            "frontend_entry": {
                "method": "POST",
                "endpoint": "/v1/text-tools/run/" + tool_id,
                "fields": ["text", "options"],
                "text_placeholder": _EXAMPLES[tool_id][0],
                "example_text": _EXAMPLES[tool_id][1],
                "example_options": _EXAMPLES[tool_id][2],
            },
        })
    connected = sum(1 for tool in tools if tool["api_connected"])
    return {
        "total": len(tools),
        "api_connected": connected,
        "api_pending": len(tools) - connected,
        "frontend_connected": connected,
        "tools": tools,
    }


@router.post("/run/{tool_id}")
def run_tool(tool_id: str, request: TextToolRunRequest) -> Dict[str, Any]:
    runner = _RUNNERS.get(tool_id)
    if runner is None:
        raise HTTPException(status_code=404, detail="unknown text tool")
    try:
        result = runner(request.text, request.options)
    except ImportError as exc:
        # Declared library absent in this environment: honest 503 the
        # panel can show, never a bare 500 or a fake result.
        raise HTTPException(
            status_code=503,
            detail="library not installed in this environment: "
                   + str(exc.name or exc)) from exc
    return {"tool": tool_id, "result": result}
