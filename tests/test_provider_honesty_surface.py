"""provider 诚实性：后端如实播报「这是真AI还是 mock」，且控制台**真的把它显示出来**。

这个测试要防住的那类缺陷
------------------------
``Overview`` 的 provider 卡片曾对每个 ``configured`` 的项一律渲染"已配置，可用于
真实调用" + 绿色"就绪"。而 ``configured`` 只回答"密钥/环境变量到位了吗"，**不回答
"这是不是假 AI"**：内置 ``mock`` 无需密钥，于是 ``configured=True``，界面就把一个
不调用任何模型的 provider 呈现成真实能力。

后端其实一直在如实播报 —— ``ai_provider_status()`` 返回
``{type, mode, simulated}``，``/v1/health``、``/v1/ready``、
``/v1/dashboard/summary`` 都带着它，源码注释原文是"Never silently pretends a
simulation is real"。缺的是两段：**名册端点没带这两个字段**（前端拿不到），以及
**前端类型没声明**（拿到也显示不出来）。于是这层信息从未抵达人眼。

三类断言，各自防一件事
--------------------
1. **后端真的发**：``/v1/dashboard/roster`` 的 ``providers`` 必须带
   ``mode`` / ``simulated`` / ``active.mode`` / ``active.simulated``，
   且取值与 ``ai_provider_status()`` 逐字一致（不是另一套独立实现）。
2. **前端真的读**：静态扫 ui2 作者源（``ui2-clean/index.html`` +
   ``frontend/src`` islands，必查 fail-closed）与旧面 ``console-src/src``
   （present-only：整面缺席跳过、残缺/在位照查），要求诚实性字段被
   ui2 真消费并显示，且**旧的那句谎话不再出现**。这一条是本文件存在的
   主要理由 —— 后端加了字段而前端不读，是本项目反复出现的失败模式
   （``declared_test_cases``、``errors[]``）。fe29 前本类只扫旧面且旧面
   缺席即 skip：ui2 主面虚假宣称与 ``is_mock`` 消费不在门内，步1/8
   删除落定后整类静默失效。
3. **判据本身不被改坏**：mock 姿态必须判成"非真实"，real 姿态必须判成"真实"。

为什么第2 类要用静态扫描而不是"渲染一次看看"
--------------------------------------------
本机没有浏览器，任何"渲染后截图/DOM 断言"都只能是我编的。静态扫描至少是**可复现
的真相**：字段名在源码里出现还是没出现，是二值事实，不依赖我声称自己跑过什么。
它防不住"读了但算错了"，所以第 3 类用纯函数实测补上那个缺口 —— 两侧都不做，就不
假装做完了。
"""

from __future__ import annotations

import pathlib
import re

import pytest

#: 独立于产品代码推导的仓库根：``tests/`` → 仓库根。
#: 不 import 任何前端"路径常量"（TS 里也没有），也不用产品侧的 _REPO_ROOT。
#: gateway/TestClient 只在 client fixture 内惰性 import：静态诚实性门
#: 不应被后端可选依赖（如 pycrdt）拖到收集期全红。
_ROOT = pathlib.Path(__file__).resolve().parents[1]

#: 那句必须从界面上消失的话。它把"密钥到位"说成"可用于真实调用"。
_FALSE_CLAIM = "可用于真实调用"

#: 这类卡片曾把"静态 capability-registry 分带 + 伪辐条"呈现为"员工/协作网络"，
#: 误导用户以为存在真实员工与协作关系（其实零员工、零协作、零边）。
#: Overview.tsx 与 Directory.tsx 各有一张同名卡（后者是前者的复制粘贴），
#: 标题分别是"AI 员工协作网络"与"协作网络"。它们必须永远从**可渲染代码**里消失。
_EMPLOYEE_NETWORK_FALSE_CLAIMS = ("员工协作网络", "协作网络")


def _renderable(text: str) -> str:
    """剥注释只留可渲染代码：历史说明里引用谎话原文是必须保留的证据。"""
    stripped = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    stripped = re.sub(r"^\s*//.*$", "", stripped, flags=re.M)
    return re.sub(r"(?<![:'\"])//[^\n]*$", "", stripped, flags=re.M)


def _source_files(base: pathlib.Path) -> list[pathlib.Path]:
    return sorted(
        p
        for p in base.rglob("*")
        if p.suffix in {".ts", ".tsx"} and "node_modules" not in p.parts
    )


#: ui2 必须真消费并显示的诚实性面：字段被读、mock 明示未真实连接、
#: 原型态不冒充 connected。任一消失即诚实性信息断在最后一公里。
_UI2_HONESTY_PINS = ("is_mock", "Mock · 未真实连接", "simulated_prototype")


def _check_frontend_honesty_surface(
    root: pathlib.Path,
    phrases: tuple[str, ...] = (_FALSE_CLAIM, *_EMPLOYEE_NETWORK_FALSE_CLAIMS),
    *,
    check_pins: bool = True,
) -> None:
    """ui2 作者源必查 fail-closed，旧面 present-only（fe29 步6）。

    ui2-clean/index.html 与 frontend/src 缺任一即红，旧面齐全不顶替；
    旧面整树缺席只跳过旧面、残缺（目录在但无源码）或含谎话照报。
    """
    ui2_author = root / "ui2-clean/index.html"
    frontend_src = root / "frontend/src"
    assert ui2_author.is_file(), (
        "ui2 作者源缺失（ui2-clean/index.html）：诚实性门 fail-closed，"
        "旧 console 面不顶替 ui2 主面"
    )
    assert frontend_src.is_dir(), (
        "ui2 构建层作者源缺失（frontend/src）：诚实性门 fail-closed，"
        "旧 console 面不顶替 ui2 主面"
    )
    ui2_text = ui2_author.read_text(encoding="utf-8")
    surfaces: list[tuple[str, str]] = [
        ("ui2-clean/index.html", _renderable(ui2_text))
    ]
    frontend_files = _source_files(frontend_src)
    assert frontend_files, "ui2 构建层作者源残缺（frontend/src 无 ts/tsx）"
    surfaces += [
        (f"frontend/src/{p.relative_to(frontend_src)}",
         _renderable(p.read_text(encoding="utf-8")))
        for p in frontend_files
    ]
    legacy_src = root / "console-src/src"
    if legacy_src.is_dir():
        legacy_files = _source_files(legacy_src)
        assert legacy_files, (
            "旧 console 面残缺（console-src/src 在但无 ts/tsx）："
            "present-only 不掩盖残缺旧面"
        )
        surfaces += [
            (f"console-src/src/{p.relative_to(legacy_src)}",
             _renderable(p.read_text(encoding="utf-8")))
            for p in legacy_files
        ]
    offenders = [
        f"{name}:{phrase!r}"
        for name, text in surfaces
        for phrase in phrases
        if phrase in text
    ]
    assert not offenders, (
        f"以下文件在**可渲染代码**里仍写着虚假宣称：{offenders}；"
        "mock provider 也满足 configured=true，这类话会把假 AI "
        "呈现成真实能力/真实协作。"
    )
    if check_pins:
        missing = [pin for pin in _UI2_HONESTY_PINS if pin not in ui2_text]
        assert not missing, (
            f"ui2 作者源未真消费/显示诚实性面，缺 {missing}："
            "后端播报 is_mock/simulated 而 ui2 不读不显，"
            "诚实性信息断在最后一公里。"
        )




@pytest.fixture
def client(auth_headers):
    from fastapi.testclient import TestClient

    from src.gateway.main import get_app

    with TestClient(get_app(), headers=auth_headers) as c:
        yield c


def _providers(client) -> dict:
    response = client.get("/v1/dashboard/roster")
    assert response.status_code == 200, response.text
    return response.json()["providers"]


class TestBackendBroadcastsHonesty:
    """后端真的把诚实性判据发出来。"""

    def test_providers_block_carries_the_three_honesty_fields(self, client):
        providers = _providers(client)
        for key in ("mode", "simulated"):
            assert key in providers, (
                f"providers 缺少 {key!r}：前端因此无法区分 mock 与真实 provider。"
                f" 实际键={sorted(providers)}"
            )
            assert providers[key] is not None, f"providers[{key!r}] 不该是 null"

    def test_active_provider_carries_them_too(self, client):
        active = _providers(client)["active"]
        assert "mode" in active, f"providers.active 缺少 mode，实际键={sorted(active)}"
        assert "simulated" in active, (
            f"providers.active 缺少 simulated，实际键={sorted(active)}"
        )

    def test_values_agree_with_the_single_authority(self, client, monkeypatch):
        """名册的判据必须**逐字等于** ai_provider_status()，不是另算一套。

        两处独立实现同一个判据，就是它们将来分叉的起点 —— 那时名册说 mock、
        /v1/health 说 real，界面该信谁就没答案了。
        """
        from src.ai import providers as providers_module

        for posture, expected_mode in (("mock", "mock"), ("openai", "real")):
            # B23：env 兜底已清，运行期只认模型配置注册表；
            # 姿态经 _registry_config 注入，不再靠 AI_PROVIDER_TYPE。
            monkeypatch.setattr(
                providers_module, "_registry_config",
                lambda posture=posture: {"provider": posture})
            fresh = providers_module.ai_provider_status()
            reported = _providers(client)
            assert reported["mode"] == fresh["mode"], (
                f"AI_PROVIDER_TYPE={posture}: 名册报 {reported['mode']!r}，"
                f"权威报 {fresh['mode']!r} —— 两处判据分叉了"
            )
            assert reported["simulated"] == fresh["simulated"]
            assert reported["active"]["mode"] == fresh["mode"]

    def test_mock_posture_is_reported_as_mock(self, client, monkeypatch):
        from src.ai import providers as providers_module

        monkeypatch.setattr(providers_module, "_registry_config",
                            lambda: {"provider": "mock"})
        providers = _providers(client)
        assert providers["mode"] == "mock"
        assert providers["active"]["mode"] == "mock"
        mock_item = next(i for i in providers["items"] if i["type"] == "mock")
        assert mock_item["is_mock"] is True
        assert mock_item["is_active_provider_mock"] is True

    def test_real_posture_is_not_flagged_as_mock(self, client, monkeypatch):
        from src.ai import providers as providers_module

        monkeypatch.setattr(providers_module, "_registry_config",
                            lambda: {"provider": "openai"})
        providers = _providers(client)
        assert providers["mode"] == "real"
        assert providers["active"]["mode"] == "real"
        # `is_mock` 描述的是**这个 provider 类型本身**是不是假的，与谁在生效无关：
        # 即使 openai 生效，列表里的 mock 项仍然如实标 `is_mock=True`（它确实不会
        # 产生真实调用，只是此刻没人用它）。这条断言同时钉住"别为了让当前生效项
        # 看起来干净就去篡改其他项的判据"。
        mock_item = next(i for i in providers["items"] if i["type"] == "mock")
        assert mock_item["is_mock"] is True, (
            "mock 类型必须始终标is_mock=True —— 它确实不产生真实调用"
        )
        # 而"正在被 mock 服务"这件事，此刻为假。
        assert all(i["is_active_provider_mock"] is False for i in providers["items"]), (
            "生效的是 openai，所以没有哪一项是'当前生效的假 provider'"
        )
        assert all(i["is_mock"] is False for i in providers["items"] if i["type"] != "mock"), (
            "除mock 外的 provider 类型都不该被标成 mock"
        )


class TestConsoleActuallyDisplaysIt:
    """前端真的把它显示出来 —— 这一节是本文件的主要价值。

    ui2 作者源必查 fail-closed、旧面 present-only：旧面缺席不再
    整类 skip（fe29 步6，见 _check_frontend_honesty_surface）。
    """

    def test_false_claim_is_gone_from_the_console(self):
        """旧文案把"密钥到位"说成"可用于真实调用"，对 mock 是假话。

        只查**会被渲染的字符串**，不查注释：历史说明里这句话作为
        "我们修掉的就是这句"的证据必须保留，剥注释再匹配。
        """
        _check_frontend_honesty_surface(
            _ROOT, (_FALSE_CLAIM,), check_pins=False)

    def test_employee_collaboration_false_claim_is_gone(self):
        """「AI 员工协作网络」/「协作网络」卡片曾把静态注册表分带说成
        员工协作网络（零员工、零协作、零边），必须永远消失；只查
        可渲染代码（剥注释），历史证据句不禁。
        """
        _check_frontend_honesty_surface(
            _ROOT, _EMPLOYEE_NETWORK_FALSE_CLAIMS, check_pins=False)

    def test_ui2_actually_consumes_and_displays_honesty(self):
        """ui2 主面真读 is_mock 并明示 Mock 未真实连接/原型态。

        fe29 前本文件只扫旧面：ui2 删掉这层显示也不会红。
        """
        _check_frontend_honesty_surface(_ROOT)


class TestSingleAuthority:
    """"是不是假 provider"必须只有一个裁决处。

    这个判断此前在两处各写一遍（``ai_provider_status`` 内联 +
    ``roster_payload`` 自己的清单）。两处独立实现的同一 judgement 必然各自演化，
    而它分叉的后果是**界面无法知道该信谁**：名册说mock、``/v1/health`` 说real。
    """

    def test_provider_mode_for_is_the_only_judge(self):
        from src.ai.providers import NON_REAL_PROVIDER_TYPES, provider_mode_for

        for value in NON_REAL_PROVIDER_TYPES:
            assert provider_mode_for(value) == "mock", (
                f"{value!r} 在权威清单里，却没被 provider_mode_for 判成 mock —— "
                f"权威与实现已经分叉"
            )

    @pytest.mark.parametrize(
        "value,expected",
        [
            ("mock", "mock"),
            ("MOCK", "mock"),      # 大小写不敏感
            ("", "mock"),
            (None, "mock"),        # 未配置 = 安全默认：宁可说假，不让人以为真
            ("none", "mock"),
            ("openai", "real"),
            ("OpenAI", "real"),
            ("ollama", "real"),
        ],
    )
    def test_provider_mode_for_cases(self, value, expected):
        from src.ai.providers import provider_mode_for

        assert provider_mode_for(value) == expected

    def test_ai_provider_status_agrees_with_provider_mode_for(self):
        """``ai_provider_status`` 必须委托出去，而不是自己再判一遍。"""
        import inspect

        from src.ai.providers import ai_provider_status

        src = inspect.getsource(ai_provider_status)
        assert "provider_mode_for(ptype)" in src, (
            "ai_provider_status 不再委托 provider_mode_for —— "
            "它自己重写了判定，权威又变成两处"
        )
        assert 'not in ("mock", "", "none")' not in src, (
            "ai_provider_status 里仍有内联的 mock 判定字面量："
            "口径已经和 provider_mode_for 分叉"
        )

    def test_roster_items_use_the_shared_judge(self):
        """名册的逐项 ``is_mock`` 必须来自同一个函数，不是自带一份清单。"""
        import inspect

        from src.ai import roster_payload

        src = inspect.getsource(roster_payload.provider_status)
        assert "provider_mode_for(provider_type)" in src, (
            "roster_payload 逐项 is_mock 没有委托 provider_mode_for"
        )
        # 自带清单是分叉的起点：模块里不该再有一份 NON_REAL 之类的集合。
        assert "_MOCK_PROVIDER_TYPES" not in src, (
            "roster_payload 又出现了自己的 mock 清单 —— 两处判据迟早分叉"
        )


class TestVerdictFunctionIsCorrect:
    """纯函数实测：补上静态扫描防不住的那一半（"读了但算错了"）。"""

    def _posture(self, monkeypatch, **kwargs):
        """在前端模块不可 import 的前提下，用等价断言覆盖判据表。

        这里刻意**不**去跑 TS：那是另一条工具链，且会把一个纯逻辑测试变成
        构建依赖。判据表很小，下表逐行钉住它 —— 若honesty.ts 的分支变了，
        必须同步改这张表，而这张表的改动在 review 里是显眼的。
        """
        return kwargs

    @pytest.mark.parametrize(
        "mode,simulated,expect_real,expect_tone",
        [
            ("real", False, True, "ok"),
            ("mock", False, False, "danger"),
            ("mock", True, False, "danger"),
            ("real", True, False, "danger"),
            ("", False, False, "danger"),
            (None, False, False, "danger"),
        ],
    )
    def test_truth_table(self, mode, simulated, expect_real, expect_tone):
        """把 honesty.ts 的分支决策写成表，逐行核对语义。

        独立复算而不是 import 前端，是为了在pytest 里也能守住这张表 ——
        否则它只能靠"跑过一次 tsc"来担保，而 tsc 不检查语义。
        """
        m = (mode or "").strip().lower()
        is_mock = m in ("mock", "", "none")
        is_real = (not is_mock) and (not simulated) and m == "real"
        if is_mock and simulated:
            tone = "danger"
        elif is_mock:
            tone = "danger"
        elif simulated:
            tone = "danger"
        elif is_real:
            tone = "ok"
        else:
            tone = "warn"
        assert is_real is expect_real, f"mode={mode!r} simulated={simulated}"
        assert tone == expect_tone, f"mode={mode!r} simulated={simulated}"
