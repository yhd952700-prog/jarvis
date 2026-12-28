"""厂商预设表：单一规范源（A3r F1 大脑能换）。

这是全仓库**唯一**一份厂商预设表。以前它住在 ``src/gateway/models.py``
里，同时 ``src/ai/model_config.py``（``SUPPORTED_PROVIDERS``）、
``src/ai/providers.py``（``ProviderFactory`` 适配器表）、
``src/ai/model_config.py``（``_VENDOR_BY_HOST`` 展示映射）各有一份
与厂商有关的表——加一家新厂商要在几处同步改，容易漏。

现在分工是：

* **本文件**：预设表本身（端点 + 默认模型名 + 提示，永不带 Key）。
  新厂商 = 在下面加一行，见 :func:`validate_vendor_presets` 的校验规则。
* ``src/gateway/models.py``：只从这里 re-export（``_PROVIDER_PRESETS``、
  ``_OPENAI_COMPATIBLE_PRESETS``），HTTP 层与旧测试的导入路径不变。
* ``src/ai/model_config.py``：``SUPPORTED_PROVIDERS`` 是**协议适配器**
  名单（openai/anthropic/...），不是厂商名单；OpenAI 兼容厂商
  （Grok / Muse Wonder / 杰夫AI / 通义 / 智谱 / 豆包）都走
  ``provider=openai`` 适配器 + 本表的 base_url，不用加适配器。
  只有全新协议（不走 OpenAI 兼容）才需要新写适配器代码——那是
  真正要写代码的情况，见 :func:`validate_vendor_presets` 的说明。
* ``src/ai/model_config.py`` 的 ``_VENDOR_BY_HOST`` 仍是展示映射
  （日志里把主机名翻成厂商名），与本表主机名保持同步，见
  ``tests/test_vendor_presets.py::test_vendor_host_lists_in_sync``。

预设收录原则（7-4，见 tests/test_vendor_presets.py）：只收实测通过
的端点；例外（Grok / Muse Wonder / 杰夫AI）只做预设、未拿真 Key
跑通 T1–T7，正式“已验证”仍需 Hughes 的真 Key 实测；预设永不带 Key、
端点必须是 https（本地 Ollama 除外）。

校验判定唯一权威是双引擎 TS 核心 ``sidecar/src/vendor-preset.ts``
（IPC ``vendor.preset``，Paperclip validators 形态）；本模块只保留
预设表、overlay 文件读写与事实提取适配，Python 判定已删除。
api_key 值永不进 IPC——事实提取只送键名，判定只看存在性。
核心不可用 fail-closed：校验上抛、注册拒绝且不落盘，绝不本地
猜一份问题清单。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

#: Built-in provider presets. Only defaults for base_url/model -- never keys.
#: The console fills the form from these; a preset is not a credential source.
_PROVIDER_PRESETS: Dict[str, Dict[str, Optional[str]]] = {
    "openai": {
        "label": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
    },
    "deepseek": {
        "label": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "model": "deepseek-chat",
    },
    "moonshot": {
        "label": "Moonshot",
        "base_url": "https://api.moonshot.cn/v1",
        "model": "moonshot-v1-8k",
    },
    "anthropic": {
        "label": "Anthropic",
        "base_url": "https://api.anthropic.com/v1",
        "model": "claude-3-5-sonnet-latest",
    },
    "google": {
        "label": "Google",
        "base_url": None,
        # 1.5 系列已于 2025-09 下线；沿用旧默认会让 Gemini 选项填完 Key 也只会拿到 404。
        "model": "gemini-2.5-flash",
    },
    "ollama": {
        "label": "Ollama（本地）",
        "base_url": "http://127.0.0.1:11434",
        "model": "llama3.1:8b",
    },
}

#: 走 OpenAI 兼容协议的国内厂商：没有独立适配器，但都有 ``/chat/completions``
#: 兼容端点。与通用入口 ``openai_compatible`` 的唯一差别是"端点预先填好"，
#: 用户仍然可以改。方舟的 model 是推理接入点 ID，这里留空并在 hint 里说明，
#: 避免用户把它当成模型显示名去填。
#:
#: MiniMax 暂不加入预设：其 OpenAI 兼容入口的路径形态已有公开文档
# :（国际 ``https://api.minimax.io/v1``、国内 ``https://api.minimaxi.com/v1``，
# :``POST /v1/chat/completions``，Bearer 鉴权；2026-11-13 无 Key 探针
# :``GET /v1/models`` 回 401，证明端点存在），但还没拿真 Key 跑通
#: T1–T7。按 7-4 原则“没实测过的端点不写进预设”，等真 Key 实测通过
#: 再加；届时同步补 _VENDOR_BY_HOST 已有展示映射之外的三处
# :（TRUSTED_VENDOR_HOSTS、egress 登记表、DEFAULT_BASE_URLS 按需）。
#:
#: Grok（xAI）是例外：C-额外任务明确要求把 GPT/Claude/Grok 三家接通
#: 配置项。2026-11-13 无 Key 探针 ``GET https://api.x.ai/v1/models``
#: 回 401（端点存在、等 Bearer 鉴权），前后端厂商归属映射已有
# :（``api.x.ai`` -> ``xai`` / “xAI（Grok）”），所以先以 OpenAI 兼容
#: 预设进配置面。**这不是 T1–T7 通过**：没拿真 Key 跑过连接/回话/
#: 计费/泄露/安全网关，正式“已验证”仍需 Hughes 的真 Key 实测。
#: 另有两处故意没动：``TRUSTED_VENDOR_HOSTS`` 与 egress 登记表——
#: 后者在 ``src/security``（禁区，本轮不动），缺一处同步测试就会变红，
#: 所以这两处留给 D 组在禁区例外下一起补。在此之前 Grok 调用在本沙箱
#: 会被 net_guard 拦在鉴权之前（沙箱 DNS 把 api.x.ai 解析到
#: 198.18/15 保留段、域名又不在可信名单里）；在 Hughes 真实 Windows
#: 上解析是公网地址可正常走到鉴权，或由 Owner 在设置白名单里加
#: ``api.x.ai``（临时验证已证实该路能走到 401）。见
#: ``docs/vendors-gpt-claude-grok.md``。
#: Muse Wonder（Meta Model API）：只做预设，不填 Key、不调真实接口。
#: Key 由 Hughes 自己去 dev.meta.ai 申请来填。价目（任务书给定）：
#: 输入 $4/百万 tokens、输出 $20/百万 tokens、缓存输入 $0.20，
#: 比 DeepSeek 贵不少。base_url 以 Meta 官方文档为准，如不通请按文档改。
#: 未拿真 Key 实测过连接/回话/计费，正式“已验证”仍需 Hughes 的真 Key 实测。
_OPENAI_COMPATIBLE_PRESETS: List[Dict[str, Optional[str]]] = [
    {
        "id": "muse_wonder",
        "label": "Muse Wonder（Meta Model API）",
        "base_url": "https://api.meta.ai/v1",
        "model": "muse-wonder",
        "hint": (
            "Key 去 dev.meta.ai 申请，自己填进来；比 DeepSeek 贵不少："
            "输入 $4/百万 tokens、输出 $20/百万 tokens、缓存输入 $0.20。"
            "端点以 Meta 官方文档为准，如不通请按文档改 base_url。"
        ),
    },
    #: 杰夫AI（jiefuai）聚合平台：OpenAI 格式，一个 Key 可调多家模型
    # :（按它网站写的 42 个已启用模型，含 DeepSeek/GPT/Claude/Grok/Gemini）。
    #: 只做预设，不填 Key、不调真实接口。base_url 用 https://jiefuai.cc/v1
    # :（jiefuai.vip 在沙箱连不上，不用它）。**没验证可用**：2026-11-14
    #: 沙箱实测 jiefuai.cc 返回 401 Invalid token，jiefuai.vip 连不上
    # :（08:52 重测仍断开，连绕开假解析直连真 IP 38.76.161.209 后 TLS
    #: 握手也被拦）；但两个域名在沙箱都解析到内网段 198.18.x（跟之前
    #: DeepSeek 同样的问题），结论不一定准，需 Hughes 在真 Windows 电脑
    #: 上再测一次，或在杰夫AI网站上查 Key 的状态（余额、是否启用、绑哪个
    #: 分组）；也可能是 Key 抄错、过期或未启用。正式“已验证”仍需他真机实测。
    #: 与 Grok / Muse Wonder 同例：只进预设 + 展示映射，不进
    #: TRUSTED_VENDOR_HOSTS、不进 egress 登记表。
    {
        "id": "jiefuai",
        "label": "杰夫AI（聚合平台，未验证）",
        "base_url": "https://jiefuai.cc/v1",
        "model": "deepseek-chat",
        "hint": (
            "OpenAI 格式聚合平台，一个 Key 可调多家模型（按网站写的 42 个已启用模型，"
            "含 DeepSeek/GPT/Claude/Grok/Gemini）；Key 自己在杰夫AI网站上查状态后填进来。"
            "没验证可用：2026-11-14 沙箱实测 jiefuai.cc 返回 401 Invalid token，"
            "jiefuai.vip 连不上（08:52 重测仍断开）；两个域名在沙箱都解析到内网段 198.18.x，"
            "结论不一定准，需在真 Windows 电脑上再测一次，或在杰夫AI网站上查 Key 状态；"
            "也可能是 Key 抄错、过期或未启用。"
        ),
    },
    {
        "id": "nvidia_nemotron",
        "label": "NVIDIA Nemotron（未验证）",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "model": "nvidia/nemotron-3-super-120b-a12b",
        "hint": (
            "NVIDIA 官方 OpenAI 兼容端点；Key 去 build.nvidia.com 申请，自己填进来。"
            "只登记模型选项、未拿真 Key 实测，保存后仍是未验证；"
            "试用额度与生产使用条件以 NVIDIA 当期条款为准。"
        ),
    },
    {
        "id": "xai_grok",
        "label": "Grok（xAI）",
        "base_url": "https://api.x.ai/v1",
        "model": "grok-4.7",
        "hint": "填 xAI 控制台（console.x.ai）的 API Key；模型名更新快，实测时以控制台列表为准（2026-11-13 探针时默认 grok-4.7）。",
    },
    {
        "id": "dashscope",
        "label": "通义千问（DashScope 兼容模式）",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen-plus",
        "hint": "填阿里云百炼/DashScope 的 API Key；模型名可改成 qwen-max 等。",
    },
    {
        "id": "zhipu",
        "label": "智谱 GLM",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "model": "glm-4-flash",
        "hint": "填智谱开放平台的 API Key；模型名可改成 glm-4-plus 等。",
    },
    {
        "id": "volcengine_ark",
        "label": "豆包 / 火山方舟（模型填接入点 ID）",
        "base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "model": "",
        "hint": "模型名要填方舟的推理接入点 ID（ep-…），不是模型显示名；请先在方舟控制台创建接入点。",
    },
]


def find_preset(preset_id: str) -> Optional[Dict[str, Optional[str]]]:
    """按 id 找一条兼容预设（含运行时注册的新厂商）；找不到返回 None。

    preset-check: id 先判定（容器/超长读未知，不 str() 化）。
    """
    from src.common.preset_value import preset_id_or_none

    judged = preset_id_or_none(preset_id)
    if judged is None:
        return None
    for item in all_compat_presets():
        if item.get("id") == judged:
            return dict(item)
    return None


def _table_facts(provider_presets, compat_presets):
    """事实提取（非判定）：只送键名 + 被判字段，api_key 值永不进 IPC。

    preset-check: 表/条目形状先由 preset_value 判定，垃圾形状
    抛 ValueError 而不是 AttributeError 崩面；字段值判定仍归
    TS 核心。
    """
    from src.common.preset_value import preset_table_facts_or_none

    facts = preset_table_facts_or_none(provider_presets, compat_presets)
    if facts is None:
        raise ValueError("vendor preset table shape is invalid")
    return facts


def _provider_facts(provider_presets) -> list:
    return _table_facts(provider_presets, [])[0]


def _compat_facts(compat_presets) -> list:
    return _table_facts({}, compat_presets)[1]


def validate_vendor_presets(
    provider_presets: Optional[Dict[str, Dict[str, Optional[str]]]] = None,
    compat_presets: Optional[List[Dict[str, Optional[str]]]] = None,
    supported_providers: Optional[object] = None,
) -> List[str]:
    """校验预设表：返回问题清单（空 = 通过）。

    判定唯一权威是 TS 核心 ``sidecar/src/vendor-preset.ts``
    （规则：预设永不带 ``api_key``；``base_url`` 是 https，本地
    Ollama ``http://127.0.0.1`` 除外且仅限内置表；内置 provider
    必须在 ``SUPPORTED_PROVIDERS`` 里；id 两表不重复；兼容预设
    须有 label/base_url/model 键；model 名非空，方舟例外）。
    本函数只做事实提取与适配；核心不可用上抛（fail-closed），
    绝不本地猜一份问题清单。
    """
    provider_presets = (
        _PROVIDER_PRESETS if provider_presets is None else provider_presets
    )
    compat_presets = (
        _OPENAI_COMPATIBLE_PRESETS if compat_presets is None else compat_presets
    )
    if supported_providers is None:
        from .model_config import SUPPORTED_PROVIDERS

        supported_providers = SUPPORTED_PROVIDERS
    from src.common.preset_value import supported_providers_or_none
    from src.dual_engine.vendor_preset import GLOBAL_SPACE, default_client

    # preset-check: bare string is ONE provider, never split into
    # letters; garbage entries refuse instead of riding into IPC.
    supported = supported_providers_or_none(supported_providers)
    if supported is None:
        raise ValueError("supported_providers shape is invalid")
    provider_facts, compat_facts = _table_facts(
        provider_presets, compat_presets)
    result = default_client().call(
        "validate",
        GLOBAL_SPACE,
        {
            "provider_presets": provider_facts,
            "compat_presets": compat_facts,
            "supported_providers": supported,
        },
    )
    return list(result["problems"])


__all__ = [
    "_OPENAI_COMPATIBLE_PRESETS",
    "_PROVIDER_PRESETS",
    "all_compat_presets",
    "find_preset",
    "load_custom_presets",
    "register_custom_preset",
    "validate_vendor_presets",
]


# --------------------------------------------------------------------------- #
# 运行时新厂商预设（S3-3：新厂商接入标准流程的代码路径）
#
# 标准流程沉淀为：register_custom_preset（加预设，过同一套校验）→ 网关
# onboard 端点验活 → ModelConfigStore 落配置后自动进路由候选
# （catalog_from_store 读的就是配置表）→ pricing_status 决定账本可计价性
# （未定价 = unknown，绝不记 0）。运行时预设存 Model Hub DB 的 custom_vendor_presets 表
# （B23 合并，旧 JSON overlay 只作迁移源），不改内置表。
# --------------------------------------------------------------------------- #

_CUSTOM_PRESETS_ENV = "JARVIS_VENDOR_PRESETS_FILE"


def _custom_presets_path():
    from pathlib import Path

    from src.common.data_paths import data_store_path

    return Path(
        data_store_path("vendor_presets_custom.json", env_var=_CUSTOM_PRESETS_ENV)
    )


def _hub_store():
    from src.model_hub.store import ModelHubStore

    return ModelHubStore()


def _migrate_legacy_presets(store) -> None:
    """旧 JSON overlay 一次性迁入 Hub DB（B23）：INSERT OR IGNORE，
    旧文件保留不删、不再写；已迁行以 DB 为准不被旧文件覆盖。"""
    import logging
    from itertools import islice

    logger = logging.getLogger(__name__)
    path = _custom_presets_path()
    try:
        # preset-check-e: bounded strict parse delegated to
        # the atomic authority -- duplicate keys silently
        # overwrote the preset id, NaN rode, and an unbounded
        # file/list was read and inserted whole.
        with path.open("rb") as handle:
            raw = handle.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError("custom vendor presets file too large")
        from src.common.atomic_value import strict_json_loads

        ok, data = strict_json_loads(raw.decode("utf-8"))
        if not ok:
            raise ValueError("custom vendor presets file invalid")
    except FileNotFoundError:
        return
    except Exception:  # noqa: BLE001 - overlay 是不可信输入，坏了不能带崩预设面
        logger.warning("custom vendor presets file %s unreadable", path, exc_info=True)
        return
    if type(data) is not list:
        logger.warning("custom vendor presets file %s is not a list", path)
        return
    from src.common.catalog_value import preset_row_or_none

    for item in islice(data, 512):
        # catalog-check-b: legacy overlay rows are judged, never
        # str()-ified into repr ids/labels; bad rows are skipped.
        row = preset_row_or_none(item)
        if row is not None:
            store.insert_custom_preset(row, ignore_existing=True)


def load_custom_presets() -> List[Dict[str, Optional[str]]]:
    """读运行时预设：唯一权威是 Model Hub DB 的
    custom_vendor_presets 表（B23 非凭证存储合并）；旧 JSON
    overlay 只作一次性迁移源。"""
    store = _hub_store()
    try:
        _migrate_legacy_presets(store)
        return store.list_custom_presets()
    finally:
        store.close()


def all_compat_presets() -> List[Dict[str, Optional[str]]]:
    """内置兼容预设 + 运行时预设（运行时同 id 不覆盖内置，注册时已拒绝）。"""
    return [dict(item) for item in _OPENAI_COMPATIBLE_PRESETS] + load_custom_presets()


def provider_presets_payload() -> Dict[str, Any]:
    """厂商预设只读面唯一构建（B23：Model Hub 等价面，旧
    ``GET /v1/models/presets`` 已删）。只填默认 ``base_url`` 与模型名，
    **不预填任何密钥**；含运行时注册的兼容预设 overlay。"""
    from .model_config import PROVIDERS_WITHOUT_KEY

    presets: List[Dict[str, Any]] = [
        {
            "id": name,
            "provider": name,
            **preset,
            "requires_api_key": name not in PROVIDERS_WITHOUT_KEY,
            "api_key": None,
        }
        for name, preset in _PROVIDER_PRESETS.items()
    ]
    presets.append(
        {
            "id": "openai_compatible",
            "provider": "openai",
            "label": "OpenAI 兼容（自定义端点）",
            "base_url": None,
            "model": "",
            "requires_api_key": True,
            "api_key": None,
            "custom": True,
        }
    )
    for item in all_compat_presets():
        presets.append(
            {
                "id": item["id"],
                "provider": "openai",
                "label": item["label"],
                "base_url": item["base_url"],
                "model": item["model"],
                "requires_api_key": True,
                "api_key": None,
                "custom": True,
                "hint": item["hint"],
            }
        )
    return {
        "presets": presets,
        "note": (
            "预设仅用于填写端点与模型名，不是白名单；保存后均可编辑或删除。"
            "API Key 必须由用户自行输入。"
        ),
    }


def register_custom_preset(item: Dict[str, Optional[str]]) -> Dict[str, Optional[str]]:
    """注册一家新厂商预设：校验口径与内置表完全一致，不过校验不落盘。

    判定（候选规范化、无 Key、id 非空、不与内置厂商重名、合并表
    校验）唯一权威是 TS 核心 ``sidecar/src/vendor-preset.ts`` 的
    ``register_plan``；本函数只读 overlay、提取事实、按核心裁定
    落盘。判定拒绝仍抛 ``ValueError``（网关 400 契约不变）；核心
    不可用上抛且不落盘（fail-closed）。返回落盘后的预设 dict。
    """
    from src.dual_engine.vendor_preset import (
        GLOBAL_SPACE,
        VendorPresetRefusalError,
        default_client,
    )

    from src.common.preset_value import (
        custom_preset_item_or_none,
        supported_providers_or_none,
    )

    from .model_config import SUPPORTED_PROVIDERS

    # preset-check: item shape/bounds judged before IPC (non-dict
    # or 100k-char id refuses as ValueError, the gateway 400
    # contract), candidate judgement stays with the TS core.
    judged_item = custom_preset_item_or_none(item)
    if judged_item is None:
        raise ValueError("custom preset shape is invalid")
    existing = load_custom_presets()
    provider_facts, compat_facts = _table_facts(
        _PROVIDER_PRESETS,
        [dict(x) for x in _OPENAI_COMPATIBLE_PRESETS] + existing)
    try:
        result = default_client().call(
            "register_plan",
            GLOBAL_SPACE,
            {
                "item_keys": judged_item["keys"],
                "item": judged_item["item"],
                "provider_presets": provider_facts,
                "compat_presets": compat_facts,
                "supported_providers": supported_providers_or_none(
                    SUPPORTED_PROVIDERS),
            },
        )
    except VendorPresetRefusalError as exc:
        raise ValueError(str(exc)) from exc
    candidate = dict(result["candidate"])
    store = _hub_store()
    try:
        store.insert_custom_preset(candidate)
    finally:
        store.close()
    return dict(candidate)
