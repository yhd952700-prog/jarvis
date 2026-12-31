"""出站主机登记表：谁在什么时候把什么发到哪个域名。

为什么需要它
------------
一次性抓包只能证明"当时没发"；它拦不住下一个人在新代码里悄悄加一个
``urllib.request.urlopen("https://<某个未登记域名>/...")``。本表把"允许
出站的主机"变成一份**必须显式登记**的清单：

* 每条登记说明：哪个域名、什么功能触发、发什么字段、是否含个人信息、
  默认状态、在哪份用户可见文案里披露过；
* ``tests/security/test_egress_registry.py`` 扫描 ``src/`` 里出现的每个
  ``http(s)://`` 主机，逐个核对是否在本表里；**未登记即测试失败**；
* 不是真正发起请求的主机（结果链接、XML 命名空间、文档示例、清单占位符）
  也必须登记，只是 ``egress=False`` 并写清原因 —— 宁可多一条解释，也不留
  一个"看起来像出站但没人知道它是什么"的域名。

维护约定
--------
新增任何会发请求的域名时，先加一条 ``EgressEntry``，再写代码。新增只作为
链接展示、从不请求的域名时，同样加一条并设 ``egress=False``。本表只覆盖
随产品发布的 ``src/``；``scripts/`` 与前端构建产物不在扫描范围。

字段说明
--------
``feature``       功能名（人话，用于审计与客服解释）。
``trigger``       什么动作会触发（"用户发消息" / "用户开启联网检索" / ...）。
``fields``        实际发出去的字段（不要写"数据"这种模糊词）。
``personal_data`` 是否可能包含个人信息：``"否"`` / ``"是"`` / ``"视配置"``。
``default_state`` 默认状态：``"关闭"`` / ``"未配置即关闭"`` / ``"仅链接"``。
``disclosed_in``  用户可见的披露文案位置（仓库相对路径）；``egress=True`` 的
                  条目必须至少有一处，且文件必须真实存在。
``egress``        本进程是否真的会向该主机发起网络请求。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from src.common.registry_value import (
    egress_disclosed_in_or_none,
    egress_host_or_none,
    egress_is_loopback,
    egress_personal_data_or_none,
    egress_text_or_none,
    flag_or_none,
)


@dataclass(frozen=True)
class EgressEntry:
    feature: str
    trigger: str
    fields: str
    personal_data: str
    default_state: str
    disclosed_in: Tuple[str, ...] = field(default_factory=tuple)
    egress: bool = True

    def __post_init__(self) -> None:
        # registry-check-f: direct construction judged by the sole
        # authority registry_value; garbage (container fields, bare-str
        # disclosed_in, egress="false") never registers.
        for name in ("feature", "trigger", "fields", "default_state"):
            judged = egress_text_or_none(getattr(self, name))
            if judged is None:
                raise ValueError("invalid egress entry")
            object.__setattr__(self, name, judged)
        personal = egress_personal_data_or_none(self.personal_data)
        disclosed = egress_disclosed_in_or_none(self.disclosed_in)
        egress = flag_or_none(self.egress)
        if personal is None or disclosed is None or egress is None:
            raise ValueError("invalid egress entry")
        object.__setattr__(self, "personal_data", personal)
        object.__setattr__(self, "disclosed_in", disclosed)
        object.__setattr__(self, "egress", egress)


def _judged_entry(value: Any) -> Optional[EgressEntry]:
    """Re-judge a (possibly tampered) registry row; garbage reads None."""
    if type(value) is not EgressEntry:
        return None
    try:
        return EgressEntry(
            feature=value.feature, trigger=value.trigger,
            fields=value.fields, personal_data=value.personal_data,
            default_state=value.default_state,
            disclosed_in=value.disclosed_in, egress=value.egress)
    except (ValueError, AttributeError):
        return None


def _judged_registry() -> Dict[str, EgressEntry]:
    out: Dict[str, EgressEntry] = {}
    if type(EGRESS_REGISTRY) is not dict:
        return out
    for host, entry in list(EGRESS_REGISTRY.items())[:10000]:
        judged_host = egress_host_or_none(host)
        judged = _judged_entry(entry)
        if judged_host is not None and judged is not None:
            out[judged_host] = judged
    return out


# 披露面改指 ui2 作者源（console 十查·插件/事件，patch3 分片1）：
# ui2 设置/关于面经 /v1/network/egress 渲染本登记表（唯一真相），
# 旧驾驶舱页面不再是披露权威，删树不丢披露证据。
_UI2_DISCLOSURE = "ui2-clean/index.html"

_MODEL_DISCLOSURE = (
    "installer/assets/BEFORE-INSTALL.txt",
    _UI2_DISCLOSURE,
)

_RESEARCH_DISCLOSURE = (
    "installer/assets/BEFORE-INSTALL.txt",
    "scripts/first_run_wizard.py",
    "scripts/first_run_gui.py",
    _UI2_DISCLOSURE,
)

_INTEGRATION_DISCLOSURE = (
    "installer/assets/BEFORE-INSTALL.txt",
    _UI2_DISCLOSURE,
)

_OPS_DISCLOSURE = (
    "installer/assets/BEFORE-INSTALL.txt",
    _UI2_DISCLOSURE,
)

#: 域名 -> 登记。键必须是小写主机名（不含协议、路径、端口）。
EGRESS_REGISTRY: Dict[str, EgressEntry] = {
    # ── 云端模型 / 云端向量化（用户显式配置才会发生） ───────────────────
    "api.openai.com": EgressEntry(
        feature="云端模型（OpenAI）与云端向量化",
        trigger="用户配置 OpenAI 模型并发消息；或显式选择 openai embedding",
        fields="系统提示、最近对话、当前问题、知识片段与 embedding 输入文本；Authorization: Bearer",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    "api.anthropic.com": EgressEntry(
        feature="云端模型（Anthropic Claude）",
        trigger="用户配置 Anthropic 模型并发消息",
        fields="系统提示、最近对话、当前问题、知识片段；x-api-key",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    "auth.openai.com": EgressEntry(
        feature="订阅 OAuth 授权（OpenAI/ChatGPT）",
        trigger="用户在连接模型页主动发起 ChatGPT 订阅授权并完成回跳兑换",
        fields="授权码（client_id、redirect_uri、PKCE code_verifier）；兑换得到的访问与刷新令牌只存本地保险库",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    "claude.ai": EgressEntry(
        feature="订阅 OAuth 授权页（Anthropic/Claude）",
        trigger="用户在连接模型页主动发起 Claude 订阅授权，浏览器跳转官方授权页",
        fields="仅授权链接参数（client_id、redirect_uri、scope、state、PKCE challenge）；本进程不向该主机发请求，token 兑换走 console.anthropic.com",
        personal_data="否",
        default_state="仅链接",
        disclosed_in=_MODEL_DISCLOSURE,
        egress=False,
    ),
    "console.anthropic.com": EgressEntry(
        feature="订阅 OAuth 兑换（Anthropic/Claude）",
        trigger="用户完成 Claude 订阅授权回跳后兑换 token",
        fields="授权码（client_id、redirect_uri、PKCE code_verifier）；兑换得到的访问与刷新令牌只存本地保险库",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    "openrouter.ai": EgressEntry(
        feature="云端模型（OpenRouter 聚合）",
        trigger="用户配置 OpenRouter 模型并发消息",
        fields="系统提示、最近对话、当前问题、知识片段；Authorization: Bearer",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    "generativelanguage.googleapis.com": EgressEntry(
        feature="云端模型（Google Gemini）",
        trigger="用户配置 Gemini 模型并发消息",
        fields="系统提示、最近对话、当前问题、知识片段；x-goog-api-key",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    "api.deepseek.com": EgressEntry(
        feature="云端模型（DeepSeek）",
        trigger="用户配置 DeepSeek 模型并发消息",
        fields="系统提示、最近对话、当前问题、知识片段；Authorization: Bearer",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    "integrate.api.nvidia.com": EgressEntry(
        feature="云端模型（NVIDIA Nemotron）",
        trigger="用户配置 NVIDIA Nemotron 模型并发消息",
        fields="系统提示、最近对话、当前问题、知识片段；Authorization: Bearer",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    "api.moonshot.cn": EgressEntry(
        feature="云端模型（月之暗面 Kimi）",
        trigger="用户配置 Kimi 模型并发消息",
        fields="系统提示、最近对话、当前问题、知识片段；Authorization: Bearer",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    "api.moonshot.ai": EgressEntry(
        feature="云端模型（月之暗面 Kimi 海外端点）",
        trigger="用户配置 Kimi 模型并发消息",
        fields="系统提示、最近对话、当前问题、知识片段；Authorization: Bearer",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    "dashscope.aliyuncs.com": EgressEntry(
        feature="云端模型（阿里云百炼 / DashScope 兼容模式）",
        trigger="用户选择通义千问预设或自定义该地址并发消息",
        fields="系统提示、最近对话、当前问题、知识片段；Authorization: Bearer",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    "open.bigmodel.cn": EgressEntry(
        feature="云端模型（智谱 GLM）",
        trigger="用户选择智谱 GLM 预设或自定义该地址并发消息",
        fields="系统提示、最近对话、当前问题、知识片段；Authorization: Bearer",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    "ark.cn-beijing.volces.com": EgressEntry(
        feature="云端模型（豆包 / 火山方舟）",
        trigger="用户选择火山方舟预设并填入推理接入点 ID 后发消息",
        fields="系统提示、最近对话、当前问题、知识片段；Authorization: Bearer",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    # MiniMax（2026-11-13 D 组门禁 NO-GO 修复轮窄口例外补登，见
    # ~/workspace/verify-d-20261113/gate/egress-exception.md）：
    # 国际 api.minimax.io/v1、国内 api.minimaxi.com/v1 是 MiniMax 公开的
    # OpenAI 兼容端点（docs/more-vendors-candidates.md；2026-11-13 无 Key
    # 探针 GET /v1/models 回 401，证明端点存在）；src/ai/model_config.py
    # 已有这两个主机的厂商归属映射（minimax）。用户在 OpenAI 兼容配置里
    # 填入该端点并发消息时，本进程真实向其发请求，故 egress=True。
    # MiniMax 暂未进预设（未拿真 Key 跑通 T1–T7），登记先行是为让出站
    # 扫描（tests/security/test_egress_registry.py）不再把注释/映射里
    # 已出现的真实端点当成"未登记"。
    "api.minimax.io": EgressEntry(
        feature="云端模型（MiniMax 国际端点）",
        trigger="用户在 OpenAI 兼容配置里填入 MiniMax 国际端点并发消息",
        fields="系统提示、最近对话、当前问题、知识片段；Authorization: Bearer",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    "api.minimaxi.com": EgressEntry(
        feature="云端模型（MiniMax 国内端点）",
        trigger="用户在 OpenAI 兼容配置里填入 MiniMax 国内端点并发消息",
        fields="系统提示、最近对话、当前问题、知识片段；Authorization: Bearer",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    # Muse Wonder（2026-11-14，A3r 厂商预设）：api.meta.ai 是 Muse Wonder
    # 预设的 OpenAI 兼容端点（base_url https://api.meta.ai/v1，见
    # src/ai/vendor_presets.py）。用户选该预设并填 Key 发消息时，本进程
    # 真实向其发请求，故 egress=True；没配 Key 就不发生。
    "api.meta.ai": EgressEntry(
        feature="云端模型（Muse Wonder）",
        trigger="用户选择 Muse Wonder 预设并填入 Key 后发消息",
        fields="系统提示、最近对话、当前问题、知识片段；Authorization: Bearer",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    # 杰夫AI（2026-11-14，A3r 厂商预设）：jiefuai.cc 是杰夫AI聚合平台的
    # OpenAI 兼容端点（base_url https://jiefuai.cc/v1）。同上，用户选预设
    # 并填 Key 后才真实出站。
    "jiefuai.cc": EgressEntry(
        feature="云端模型（杰夫AI聚合）",
        trigger="用户选择杰夫AI预设并填入 Key 后发消息",
        fields="系统提示、最近对话、当前问题、知识片段；Authorization: Bearer",
        personal_data="是",
        default_state="未配置即关闭",
        disclosed_in=_MODEL_DISCLOSURE,
    ),
    # ── 联网检索（默认关闭，开启需在设置页显式授权） ──────────────────────
    "hn.algolia.com": EgressEntry(
        feature="联网检索（Hacker News）",
        trigger="用户在设置页开启「联网检索」后，助手调用检索工具",
        fields="query=提炼后的关键词、tags=story、hitsPerPage；User-Agent",
        personal_data="否（关键词已清洗：去邮箱/电话/密钥/链接并截断）",
        default_state="关闭",
        disclosed_in=_RESEARCH_DISCLOSURE,
    ),
    "api.github.com": EgressEntry(
        feature="联网检索（GitHub）+ GitHub 集成 + 漏洞情报",
        trigger="开启联网检索后调用检索；用户主动连接 GitHub 集成；显式开启漏洞情报",
        fields="检索：q=提炼后的关键词；集成：仓库/Issue 操作与 OAuth Token；情报：仓库名与可选 GITHUB_TOKEN",
        personal_data="视配置（检索词已清洗；集成内容由用户动作决定）",
        default_state="检索关闭；集成未连接；情报关闭",
        disclosed_in=_RESEARCH_DISCLOSURE + _INTEGRATION_DISCLOSURE,
    ),
    "export.arxiv.org": EgressEntry(
        feature="联网检索（arXiv）",
        trigger="用户在设置页开启「联网检索」后，助手调用检索工具",
        fields="search_query=all:提炼后的关键词、start、max_results；User-Agent",
        personal_data="否（关键词已清洗：去邮箱/电话/密钥/链接并截断）",
        default_state="关闭",
        disclosed_in=_RESEARCH_DISCLOSURE,
    ),
    # 通用网页搜索（2026-12-20 ddgs 真装入）：引擎钉死三家逐主机登记，
    # 与 web_research._ddgs backend="duckduckgo,bing,brave" 一致。
    "html.duckduckgo.com": EgressEntry(
        feature="联网检索（通用网页搜索 DuckDuckGo，经 ddgs）",
        trigger="用户在设置页开启「联网检索」后，助手调用检索工具",
        fields="q=提炼后的关键词；User-Agent",
        personal_data="否（关键词已清洗：去邮箱/电话/密钥/链接并截断）",
        default_state="关闭",
        disclosed_in=_RESEARCH_DISCLOSURE,
    ),
    "www.bing.com": EgressEntry(
        feature="联网检索（通用网页搜索 Bing，经 ddgs）",
        trigger="用户在设置页开启「联网检索」后，助手调用检索工具",
        fields="q=提炼后的关键词；User-Agent",
        personal_data="否（关键词已清洗：去邮箱/电话/密钥/链接并截断）",
        default_state="关闭",
        disclosed_in=_RESEARCH_DISCLOSURE,
    ),
    "search.brave.com": EgressEntry(
        feature="联网检索（通用网页搜索 Brave，经 ddgs）",
        trigger="用户在设置页开启「联网检索」后，助手调用检索工具",
        fields="q=提炼后的关键词；User-Agent",
        personal_data="否（关键词已清洗：去邮箱/电话/密钥/链接并截断）",
        default_state="关闭",
        disclosed_in=_RESEARCH_DISCLOSURE,
    ),
    # 证据链学术核验（integration 既有主机，2026-12-20 ddgs 合并回归补登记）
    "api.crossref.org": EgressEntry(feature="证据链学术核验（Crossref）", trigger="用户开启联网检索后核验引用", fields="DOI/标题查询词", personal_data="否", default_state="关闭", disclosed_in=_RESEARCH_DISCLOSURE),
    "api.openalex.org": EgressEntry(feature="证据链学术核验（OpenAlex）", trigger="用户开启联网检索后核验引用", fields="DOI/标题查询词", personal_data="否", default_state="关闭", disclosed_in=_RESEARCH_DISCLOSURE),
    "doi.org": EgressEntry(feature="证据链 DOI 链接（仅展示）", trigger="引用结果链接展示，本进程不请求", fields="无", personal_data="否", default_state="仅链接", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "json-schema.org": EgressEntry(feature="JSON Schema 标识 URI（非请求）", trigger="技能清单 $schema 标识字符串", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "loinc.org": EgressEntry(feature="FHIR LOINC 编码系统标识 URI（非请求）", trigger="健康摘要导出时写入 coding.system 标识字符串", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "liuhaoglobal.com": EgressEntry(feature="RSS User-Agent 联系标识（非请求）", trigger="RSS 抓取请求头标识字符串", fields="User-Agent 中的标识 URL", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "host": EgressEntry(feature="URL 归一注释占位主机（非请求）", trigger="catalog_value 注释示例 https://host:443", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "t.me": EgressEntry(feature="Telegram 发送者标识前缀解析（非请求）", trigger="发送者标识前缀解析时剥离该主机前缀，本进程不请求", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "wa.me": EgressEntry(feature="WhatsApp 发送者标识前缀解析（非请求）", trigger="发送者标识前缀解析时剥离该主机前缀，本进程不请求", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "s3.example.com": EgressEntry(feature="文本工具示例 S3 端点（非请求）", trigger="text_tools_api 示例占位字符串，本进程不请求", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "www.example.com": EgressEntry(feature="文本工具示例链接（非请求）", trigger="text_tools_api OPML 示例占位字符串，本进程不请求", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "www.topografix.com": EgressEntry(feature="GPX 命名空间标识 URI（非请求）", trigger="text_tools_api GPX 示例 xmlns 标识字符串", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "www.opengis.net": EgressEntry(feature="KML 命名空间标识 URI（非请求）", trigger="text_tools_api KML 示例 xmlns 标识字符串", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "www.garmin.com": EgressEntry(feature="TCX 命名空间标识 URI（非请求）", trigger="text_tools_api TCX 示例 xmlns 标识字符串", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "telegram.me": EgressEntry(feature="Telegram 发送者标识前缀解析（非请求）", trigger="发送者标识前缀解析时剥离该主机前缀，本进程不请求", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "www.t.me": EgressEntry(feature="Telegram 发送者标识前缀解析（非请求）", trigger="发送者标识前缀解析时剥离该主机前缀，本进程不请求", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "evil": EgressEntry(feature="schema 校验注释示例主机（非请求）", trigger="schema_value docstring 示例 http://evil 说明不安全 $ref，本进程不请求", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "www.telegram.me": EgressEntry(feature="Telegram 发送者标识前缀解析（非请求）", trigger="发送者标识前缀解析时剥离该主机前缀，本进程不请求", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "telegram.dog": EgressEntry(feature="Telegram 发送者标识前缀解析（非请求）", trigger="发送者标识前缀解析时剥离该主机前缀，本进程不请求", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "open": EgressEntry(feature="飞书/Lark webhook 脱敏正则片段（非请求）", trigger="redaction/leak_scan 正则识别 open.feishu.cn/open.larksuite.com webhook 密钥形态，本进程不请求", fields="无", personal_data="否", default_state="仅标识", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    "nodejs.org": EgressEntry(feature="Node 运行时下载（双引擎）", trigger="用户显式安装/更新 Node 运行时", fields="版本号路径", personal_data="否", default_state="关闭", disclosed_in=_RESEARCH_DISCLOSURE),
    "nominatim.openstreetmap.org": EgressEntry(feature="地图地点搜索（OpenStreetMap Nominatim）", trigger="助手调用 map_osm_search 工具时", fields="q=地点查询词、format、limit；User-Agent", personal_data="视配置（查询词可能含地点名）", default_state="关闭（工具默认关）", disclosed_in=_RESEARCH_DISCLOSURE),
    "www.openstreetmap.org": EgressEntry(feature="地图结果链接（仅展示）", trigger="地点搜索结果 map_url 展示，本进程不请求", fields="无", personal_data="否", default_state="仅链接", disclosed_in=_RESEARCH_DISCLOSURE, egress=False),
    # ── 运维可选功能（默认全部关闭） ─────────────────────────────────────
    "api.osv.dev": EgressEntry(
        feature="依赖漏洞情报（OSV）",
        trigger="运维显式设置 JARVIS_INTEL_ALLOW_NETWORK=1 后扫描依赖",
        fields="包名、生态、版本号",
        personal_data="否",
        default_state="关闭",
        disclosed_in=_OPS_DISCLOSURE,
    ),
    # ── 语音唤醒模型下载（0.4.6 新增 src/voice/wake.py 时漏登记，补缺口补上） ──
    "alphacephei.com": EgressEntry(
        feature="语音唤醒词模型下载（Vosk）",
        trigger="用户在语音设置里显式启动唤醒模型下载（start_small_model_download）",
        fields="GET 模型 zip 路径；User-Agent: Jarvis/0.4.6（不带任何用户数据）",
        personal_data="否",
        default_state="关闭（未显式下载前不请求）",
        disclosed_in=_OPS_DISCLOSURE,
    ),
    # ── 知识库本地向量模型下载（第二季 V6 新增 src/knowledge/local_embedding.py） ──
    "huggingface.co": EgressEntry(
        feature="知识库本地向量模型下载（bge-small-zh-v1.5 ONNX）",
        trigger="用户显式启动本地向量模型下载（start_local_model_download）；运行时推理全在本机，不请求",
        fields="GET 模型文件路径；User-Agent: Jarvis/knowledge-embedding（不带任何用户数据）",
        personal_data="否",
        default_state="关闭（未显式下载前不请求）",
        disclosed_in=_OPS_DISCLOSURE,
    ),
    # ── 第三方集成（只有用户主动连接后才会请求） ─────────────────────────
    "api.twitter.com": EgressEntry(
        feature="X 集成（连接验证）", trigger="用户连接 X 并验证凭据",
        fields="Bearer Token（GET /2/users/me）", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.airtable.com": EgressEntry(
        feature="Airtable 集成", trigger="用户连接 Airtable 并执行动作",
        fields="Base/Table/字段内容与 Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.box.com": EgressEntry(
        feature="Box 集成", trigger="用户连接 Box 并执行动作",
        fields="文件元数据/内容与 OAuth Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "upload.box.com": EgressEntry(
        feature="Box 集成（上传）", trigger="用户连接 Box 并上传文件",
        fields="文件内容与 OAuth Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.brevo.com": EgressEntry(
        feature="Brevo 集成", trigger="用户连接 Brevo 并发送邮件/联系人",
        fields="收件人、邮件内容与 API 密钥", personal_data="是",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.clickup.com": EgressEntry(
        feature="ClickUp 集成", trigger="用户连接 ClickUp 并执行动作",
        fields="任务内容与 API Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.dropboxapi.com": EgressEntry(
        feature="Dropbox 集成", trigger="用户连接 Dropbox 并执行动作",
        fields="文件元数据/路径与 OAuth Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "content.dropboxapi.com": EgressEntry(
        feature="Dropbox 集成（内容传输）", trigger="用户连接 Dropbox 并上传/下载",
        fields="文件内容与 OAuth Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.figma.com": EgressEntry(
        feature="Figma 集成", trigger="用户连接 Figma 并执行动作",
        fields="文件/评论内容与 Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.hubapi.com": EgressEntry(
        feature="HubSpot 集成", trigger="用户连接 HubSpot 并执行动作",
        fields="联系人/交易内容与 Token", personal_data="是",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.linear.app": EgressEntry(
        feature="Linear 集成", trigger="用户连接 Linear 并执行动作",
        fields="Issue 内容与 API Key", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.medium.com": EgressEntry(
        feature="Medium 集成", trigger="用户连接 Medium 并发布文章",
        fields="文章内容与 Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.monday.com": EgressEntry(
        feature="Monday.com 集成", trigger="用户连接 Monday 并执行动作",
        fields="看板/条目内容与 API Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.notion.com": EgressEntry(
        feature="Notion 集成", trigger="用户连接 Notion 并执行动作",
        fields="页面内容与 Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.pagerduty.com": EgressEntry(
        feature="PagerDuty 集成", trigger="用户连接 PagerDuty 并触发事件",
        fields="事件内容与 Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "na1.salesforce.com": EgressEntry(
        feature="Salesforce 集成", trigger="用户连接 Salesforce 并执行动作",
        fields="对象字段内容与 OAuth Token", personal_data="是",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.stripe.com": EgressEntry(
        feature="Stripe 集成", trigger="用户连接 Stripe 并执行动作",
        fields="客户/订单字段与 Secret Key", personal_data="是",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.telegram.org": EgressEntry(
        feature="Telegram 集成", trigger="用户连接 Telegram 并发送消息",
        fields="消息文本、chat_id、Bot Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.trello.com": EgressEntry(
        feature="Trello 集成", trigger="用户连接 Trello 并执行动作",
        fields="看板/卡片内容与 API Key/Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "api.twilio.com": EgressEntry(
        feature="Twilio 集成", trigger="用户连接 Twilio 并发送短信",
        fields="手机号、短信内容与账号标识/令牌", personal_data="是",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    # X（Twitter）集成：只读 X API v2（见 src/x/client.py，API_BASE =
    # https://api.x.com/2）：search_recent（GET /2/tweets/search/recent）、
    # 按用户名/ID 查用户与推文，Bearer 鉴权。只在用户主动连接 X 后请求。
    "api.x.com": EgressEntry(
        feature="X 集成", trigger="用户连接 X 后搜索推文、拉取用户推文",
        fields="搜索关键词、用户名/用户 ID；Bearer 鉴权头",
        personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    # Pollinations 图片生成（见 src/media/providers.py，POLLINATIONS_URL）：
    # GET 取图，提示词在 URL 路径中，可选 width/height/nologo/model/seed。
    "image.pollinations.ai": EgressEntry(
        feature="图片生成（Pollinations）", trigger="用户使用 Pollinations 图片生成功能",
        fields="图片提示词（URL 路径）、宽/高、模型、种子；无鉴权",
        personal_data="视配置",
        default_state="未配置即关闭", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    # Google Workspace（2026-11-14，A3 连接后端）：Gmail 读未读/发邮件、
    # Calendar 读建改删走这两个域名（见 src/integrations/google_workspace.py）。
    # 只有用户主动连接 Google 账号并授权后才请求。
    "gmail.googleapis.com": EgressEntry(
        feature="Google 集成（Gmail）", trigger="用户连接 Google 账号后读未读邮件、发邮件",
        fields="邮件标题/正文、收发件人；OAuth 令牌", personal_data="是",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "www.googleapis.com": EgressEntry(
        feature="Google 集成（Calendar）", trigger="用户连接 Google 账号后读建改删日历事件",
        fields="日程标题/时间/参与人；OAuth 令牌", personal_data="是",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    # Calendar 事件里的 Meet 链接只做识别/展示（google_value 解析
    # conferenceData entryPoints、google_workspace 从地点/备注抠链接），
    # 本进程从不向 meet.google.com 发请求。
    "meet.google.com": EgressEntry(
        feature="Google 集成（Meet 链接识别，仅展示）",
        trigger="解析日历事件的会议链接时识别，本进程不请求",
        fields="无", personal_data="否",
        default_state="仅链接", disclosed_in=_INTEGRATION_DISCLOSURE,
        egress=False,
    ),
    # S3-3 连接与模型（2026-11-22）：Sheets 官方接口、Meta 发布、连接中心
    # OAuth 令牌交换新增出站（见 src/integrations/google_sheets_adapter.py、
    # meta_social_adapter.py、connection_center.py）。
    "sheets.googleapis.com": EgressEntry(
        feature="Google 集成（Sheets 电子表格）", trigger="用户连接 Google 账号后读/写电子表格（写操作须经审批）",
        fields="表格单元格内容；OAuth 令牌", personal_data="是",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "oauth2.googleapis.com": EgressEntry(
        feature="Google 集成（OAuth 令牌交换）", trigger="用户在连接中心完成 Google 授权回调时换取令牌",
        fields="授权码、应用凭据（client_id/client_secret）；返回访问/刷新令牌", personal_data="否",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "graph.facebook.com": EgressEntry(
        feature="Meta 集成（Facebook/Instagram 发布）", trigger="用户连接 Meta 账号且发布动作经审批通过后发帖",
        fields="帖子文案/图片链接、Page/IG 账号 id；访问令牌", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "app.asana.com": EgressEntry(
        feature="Asana 集成", trigger="用户连接 Asana 并执行动作",
        fields="任务内容与 Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "discord.com": EgressEntry(
        feature="Discord 集成", trigger="用户连接 Discord 并发送消息",
        fields="消息文本、频道/Webhook 与 Bot Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "gitlab.com": EgressEntry(
        feature="GitLab 集成", trigger="用户连接 GitLab 并执行动作",
        fields="项目/Issue 内容与 Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "slack.com": EgressEntry(
        feature="Slack 集成", trigger="用户连接 Slack 并发送消息",
        fields="消息文本、频道、OAuth Token", personal_data="视配置",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "account.docusign.com": EgressEntry(
        feature="DocuSign 集成（OAuth 授权页与令牌交换）",
        trigger="用户在连接中心发起 DocuSign 连接时浏览器打开授权页；完成授权回调后本进程换取令牌",
        fields="授权链接参数（client_id、redirect_uri、scope、state）；授权码、应用凭据（client_id/client_secret）；返回访问/刷新令牌只存本地保险库",
        personal_data="是",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "www.fitbit.com": EgressEntry(
        feature="Fitbit 集成（OAuth 授权页）",
        trigger="用户在连接中心发起 Fitbit 连接时，由其浏览器打开授权页（本进程不请求）",
        fields="无（仅链接参数 client_id、redirect_uri、scope、state）",
        personal_data="否", default_state="仅链接", egress=False,
    ),
    "api.fitbit.com": EgressEntry(
        feature="Fitbit 集成（OAuth 令牌交换）",
        trigger="用户在连接中心完成 Fitbit 授权回调时换取令牌",
        fields="授权码、应用凭据（client_id/client_secret）；返回访问/刷新令牌只存本地保险库",
        personal_data="是",
        default_state="未连接", disclosed_in=_INTEGRATION_DISCLOSURE,
    ),
    "hooks.slack.com": EgressEntry(
        feature="Slack Webhook URL 脱敏识别",
        trigger="仅在日志/诊断脱敏时识别该主机形态，本进程不向其发请求",
        fields="无（仅识别并脱敏 Webhook 路径凭据）", personal_data="否",
        default_state="仅链接", egress=False,
    ),
    "logs-01.loggly.com": EgressEntry(
        feature="Loggly 输入 URL 脱敏识别",
        trigger="仅在日志/诊断脱敏与泄漏扫描时识别该主机形态，本进程不向其发请求",
        fields="无（仅识别并脱敏 inputs 路径凭据）", personal_data="否",
        default_state="仅链接", egress=False,
    ),
    # ── 只作为链接/占位符出现，本进程不会请求（登记以消除"看起来像出站"） ──
    "news.ycombinator.com": EgressEntry(
        feature="Hacker News 结果链接回退", trigger="检索结果缺少外链时拼出可点击链接",
        fields="无（仅展示）", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "github.com": EgressEntry(
        feature="GitHub 仓库/公告链接", trigger="展示解析后的仓库或安全公告链接",
        fields="无（仅展示）", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "x.com": EgressEntry(
        feature="X 帖子链接", trigger="展示 X 帖子的可点击链接（XPost.url 拼出，本进程不请求）",
        fields="无（仅展示）", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "accounts.google.com": EgressEntry(
        feature="Google 集成（OAuth 授权页）", trigger="用户在连接中心发起 Google 连接时，由其浏览器打开授权页（本进程不请求）",
        fields="无（仅链接）", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "osv.dev": EgressEntry(
        feature="OSV 公告链接", trigger="展示漏洞公告的可点击链接",
        fields="无（仅展示）", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "www.w3.org": EgressEntry(
        feature="XML 命名空间常量（Atom）", trigger="解析 arXiv 响应时使用，不发起请求",
        fields="无", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "push.invalid": EgressEntry(
        feature="Web Push 负载加密占位端点（RFC 2606 保留域名）",
        trigger="encrypt_payload() 未传真实订阅端点时供 pywebpush 构造订阅对象做本地 aes128gcm 加密，encode 不访问该地址；发送路径传真实端点",
        fields="无（不发起请求）", personal_data="否", default_state="仅占位",
        egress=False,
    ),
    "sqlite.org": EgressEntry(
        feature="SQLite 错误码文档链接", trigger="仅出现在源码注释里",
        fields="无", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "platform.deepseek.com": EgressEntry(
        feature="蒸馏微调通道核实（DeepSeek 官方文档链接）", trigger="仅作为通道核实结论引用的官方文档链接出现在源码里，本进程不请求",
        fields="无（仅展示）", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "platform.openai.com": EgressEntry(
        feature="蒸馏微调通道核实（OpenAI 官方文档链接）", trigger="仅作为通道核实结论引用的官方文档链接出现在源码里，本进程不请求",
        fields="无（仅展示）", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "jarvis.ai": EgressEntry(
        feature="Discord 请求头里的产品主页标识", trigger="仅作为 User-Agent 文本，不发起请求",
        fields="无", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "example.com": EgressEntry(
        feature="文档/示例占位域名", trigger="仅出现在注释与 docstring",
        fields="无", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "api.example.com": EgressEntry(
        feature="自定义模型地址报错文案里的示例地址", trigger="仅出现在 src/gateway/a3s.py 的报错提示里（“例如 https://api.example.com/v1”），不发起请求",
        fields="无", personal_data="否", default_state="仅示例",
        egress=False,
    ),
    "example": EgressEntry(
        feature="CLI 帮助示例占位", trigger="仅出现在 --manifest-url 示例",
        fields="无", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "jarvis-ai-os.example.com": EgressEntry(
        feature="Helm 清单占位主页/图标", trigger="只写进生成的 chart 元数据，本进程不请求",
        fields="无", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "charts.jarvis-ai-os.example.com": EgressEntry(
        feature="Helm 清单占位源地址", trigger="只写进生成的 chart 元数据，本进程不请求",
        fields="无", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "charts.bitnami.com": EgressEntry(
        feature="Helm 依赖仓库地址", trigger="只写进生成的 chart 依赖声明，由 Helm 自行拉取",
        fields="无", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "model-registry": EgressEntry(
        feature="集群内服务名", trigger="只写进生成的 Helm 环境变量，由部署环境解析",
        fields="无", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "user": EgressEntry(
        feature="脱敏注释里的 URL userinfo 示例", trigger="仅出现在注释里",
        fields="无", personal_data="否", default_state="仅链接",
        egress=False,
    ),
    "your-domain.atlassian.net": EgressEntry(
        feature="Jira/Confluence 租户占位域名", trigger="用户需替换成自己的租户；实际请求发往用户配置的 base_url",
        fields="Issue/页面内容与 Token（发往用户自己的站点）", personal_data="视配置",
        default_state="仅占位符", disclosed_in=_INTEGRATION_DISCLOSURE,
        egress=False,
    ),
    # 调用链（为什么本进程不会请求它）：
    #   ``src/desktop/native_window.py`` 定义 ``WEBVIEW2_BOOTSTRAPPER_URL``
    #   （微软 Evergreen Bootstrapper 官方短链，约 1.6 MB 的联网安装器）；
    #   ``src/desktop/app.py::_run_native_window`` 在 ``webview2_version()``
    #   检测不到运行时时弹提示，用户选「去安装 WebView2」后执行
    #   ``webbrowser.open(WEBVIEW2_BOOTSTRAPPER_URL)`` —— 把 URL 交给**系统
    #   默认浏览器**打开，不经过本项目的 HTTP 客户端、``src/ai/net_guard.py``
    #   的运行时校验或任何出口拦截；``EGRESS_REGISTRY`` 本身只做登记与展示
    #   （``src/gateway/networks.py`` 读取），不拦截请求。
    #   登记依据：这是给用户安装缺失依赖用的微软官方地址，不是数据回传；
    #   ``egress=False`` 只说明"本进程不发请求"，不代表放宽任意域名。
    "go.microsoft.com": EgressEntry(
        feature="WebView2 Runtime 官方下载页（缺失提示里的「去安装 WebView2」按钮）",
        trigger="仅在检测不到 WebView2 时，用户点击「去安装 WebView2」；链接由系统默认浏览器打开",
        fields="无（本进程不发起请求，URL 交给系统浏览器）",
        personal_data="否",
        default_state="仅链接",
        egress=False,
    ),
    # www.twilio.com（2026-11-13 D 组门禁 NO-GO 修复轮窄口例外补登，见
    # ~/workspace/verify-d-20261113/gate/egress-exception.md）：只出现在
    # src/ai/channels.py 的 WhatsApp 接通指引文案里（"注册一个 Twilio 账号
    # （https://www.twilio.com）"），是给用户点开注册账号的链接，由系统
    # 浏览器打开，本进程从不向它发请求；真正的 Twilio API 请求发往已登记
    # 的 api.twilio.com。故 egress=False，仅链接。
    "www.twilio.com": EgressEntry(
        feature="Twilio 账号注册页（WhatsApp 接通指引里的链接）",
        trigger="用户在 WhatsApp 接通指引里看到注册链接，点击后由系统默认浏览器打开；本进程不发起请求",
        fields="无（仅展示）",
        personal_data="否",
        default_state="仅链接",
        egress=False,
    ),
}

#: 「关于与隐私」页的功能分组：组名 -> 主机清单（主机名仍是登记表的键，
#: 这里只负责归类，不复制任何说明字段）。新增真实出站主机时，要么加进某组，
#: 要么保留在 ``EGRESS_REGISTRY`` 里由 ``grouped_egress()`` 归到「其他」——
#: 页面不会因为漏归类而少显示一条。
EGRESS_GROUPS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    (
        "云端模型与向量化（你配置 Key 后才会发生）",
        (
            "api.openai.com",
            "auth.openai.com",
            "api.anthropic.com",
            "console.anthropic.com",
            "openrouter.ai",
            "generativelanguage.googleapis.com",
            "api.deepseek.com",
            "integrate.api.nvidia.com",
            "api.moonshot.cn",
            "api.moonshot.ai",
            "api.minimax.io",
            "api.minimaxi.com",
            "api.meta.ai",
            "jiefuai.cc",
        ),
    ),
    (
        "联网检索（默认关闭，开启后才发关键词）",
        (
            "html.duckduckgo.com",
            "www.bing.com",
            "search.brave.com",
            "hn.algolia.com",
            "api.github.com",
            "export.arxiv.org",
            "api.crossref.org",
            "api.openalex.org",
            "nodejs.org",
        ),
    ),
    (
        "依赖漏洞情报（运维显式开启）",
        ("api.osv.dev",),
    ),
    (
        "语音唤醒模型（你显式下载后才会发生）",
        ("alphacephei.com",),
    ),
    (
        "第三方集成（你主动连接后才会请求）",
        (
            "api.airtable.com",
            "api.box.com",
            "upload.box.com",
            "api.brevo.com",
            "api.clickup.com",
            "api.dropboxapi.com",
            "content.dropboxapi.com",
            "api.figma.com",
            "api.hubapi.com",
            "api.linear.app",
            "api.medium.com",
            "api.monday.com",
            "api.notion.com",
            "api.pagerduty.com",
            "na1.salesforce.com",
            "api.stripe.com",
            "api.telegram.org",
            "api.trello.com",
            "api.twitter.com",
            "api.twilio.com",
            "gmail.googleapis.com",
            "www.googleapis.com",
            "app.asana.com",
            "discord.com",
            "gitlab.com",
            "slack.com",
        ),
    ),
)


def _entry_payload(host: str, entry: EgressEntry) -> Dict[str, Any]:
    return {
        "host": host,
        "feature": entry.feature,
        "trigger": entry.trigger,
        "fields": entry.fields,
        "personal_data": entry.personal_data,
        "default_state": entry.default_state,
        "egress": entry.egress,
    }


def grouped_egress() -> Dict[str, Any]:
    """登记表按功能分组的只读投影，供「关于与隐私」页直接展示。

    页面拿到的每条记录都来自 ``EGRESS_REGISTRY`` 本身，不在前端写第二份；
    只在 ``egress=True`` 的记录里分组，未归类的新主机自动落到「其他」。
    """
    registry = _judged_registry()
    groups: List[Dict[str, Any]] = []
    covered: set[str] = set()
    group_rows = EGRESS_GROUPS if type(EGRESS_GROUPS) in (tuple, list) else ()
    for row in list(group_rows)[:1000]:
        if type(row) not in (tuple, list) or len(row) != 2:
            continue
        name, hosts = row
        judged_name = egress_text_or_none(name)
        if judged_name is None or type(hosts) not in (tuple, list):
            continue
        entries = []
        for host in list(hosts)[:10000]:
            judged_host = egress_host_or_none(host)
            if judged_host is None or judged_host in covered:
                continue
            entry = registry.get(judged_host)
            if entry is not None and entry.egress is True:
                entries.append(_entry_payload(judged_host, entry))
                covered.add(judged_host)
        if entries:
            groups.append({"name": judged_name, "entries": entries})

    rest = [
        _entry_payload(host, entry)
        for host, entry in registry.items()
        if entry.egress is True and host not in covered
    ]
    if rest:
        groups.append({"name": "其他真实出站", "entries": rest})

    egress_count = sum(
        1 for entry in registry.values() if entry.egress is True)
    return {
        "total": len(registry),
        "egress_count": egress_count,
        "placeholder_count": len(registry) - egress_count,
        "groups": groups,
    }


#: 回环地址：不属于"出站"，扫描时直接跳过。
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "0.0.0.0", "::1", "[::1]"})


def is_loopback(host: Any) -> bool:
    # registry-check-f: judged by registry_value, loopback itself by
    # the sole authority common.loopback. Lookalikes such as
    # 127.evil.com are public hosts, never loopback.
    return egress_is_loopback(host)


def lookup(host: Any) -> EgressEntry | None:
    judged = egress_host_or_none(host)
    if judged is None:
        return None
    return _judged_registry().get(judged)


#: 永不登记的主机（Hughes 底线）：出现在代码里也不进 ``EGRESS_REGISTRY``，
#: ``missing_hosts()`` 会跳过它们——不是放行，而是反过来：登记表是“允许出站”
#: 的清单，把禁用的主机写进登记表本身就是错的。``api.x.ai`` 只在
#: ``src/ai/vendor_presets.py`` 里以“未注册预设”出现（Grok 预设，见该文件
#: 注释）：没有 Key、不进信任名单，``src/ai/net_guard.py`` 会在鉴权之前拦掉
#: 任何对它的真实请求；本进程永远不会向它发请求。
NEVER_REGISTER_HOSTS: frozenset = frozenset({"api.x.ai"})


def missing_hosts(hosts: Any) -> List[str]:
    """返回未登记的出站主机（已排序、去重）；回环地址不算出站。

    Bare str is one host (never split per character); a mapping reads
    its keys. Garbage entries fail closed as ``<invalid-host>`` with
    no echo, so a malformed scan can never silently pass.
    """
    if type(hosts) is str:
        rows: List[Any] = [hosts]
    elif type(hosts) is dict:
        rows = list(hosts.keys())[:10000]
    elif type(hosts) in (list, tuple, set, frozenset):
        rows = list(hosts)[:10000]
    else:
        return ["<invalid-host>"]
    registry = _judged_registry()
    missing: set[str] = set()
    for host in rows:
        judged = egress_host_or_none(host)
        if judged is None:
            if type(host) is str and not host.strip():
                continue
            missing.add("<invalid-host>")
            continue
        if egress_is_loopback(judged):
            continue
        if judged not in registry and judged not in NEVER_REGISTER_HOSTS:
            missing.add(judged)
    return sorted(missing)


__all__ = [
    "EGRESS_GROUPS",
    "EGRESS_REGISTRY",
    "EgressEntry",
    "LOOPBACK_HOSTS",
    "NEVER_REGISTER_HOSTS",
    "grouped_egress",
    "is_loopback",
    "lookup",
    "missing_hosts",
]
