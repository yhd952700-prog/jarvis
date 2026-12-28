"""品牌字面必须收敛到唯一来源：``src/brand.json``。

2026-11 的核对发现同一个产品在不同界面自称为不同主名：
``LiuHao AI OS · 鎏灏智能中枢``、``鎏灏 LIUHAO X``、``鎏灏 AI OS``，
另外还出现过错字 ``镭灏``。这条测试把口径钉死，避免下次再漂移。

口径（2026-11-12 用户改名）：主品牌 = ``Jarvis · 贾维斯``；
``LiuHao AI OS · 鎏灏智能中枢``、``LIUHAO X / 鎏灏 X`` 只作为旧称
出现，不得再自称权威主名。工作台名字可改（见 ``src/brand.py`` 的
``resolve_brand``）：``src/brand.json`` 只提供出厂默认值，运行时
名字存在数据目录的 ``workspace_settings.json`` 里。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

from src.brand import BRAND_LOCKUP, BRAND_NAME_EN, BRAND_NAME_ZH  # noqa: E402
from src.version import APP_VERSION  # noqa: E402


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def _brand_json() -> dict:
    return json.loads(_read(REPO / "src" / "brand.json"))


def _legacy_surface_present(paths: list[Path]) -> bool:
    """旧 console 面 present-only 判定（console 退役步6 前置）。

    整面缺席（步1/8 删除落定态）返回 False 跳过旧面检查；整面在位
    返回 True 照查照报；只剩一部分是残缺面，必须红——不能借
    present-only 把半删状态静默放行。ui2 主面不在此列：必查
    fail-closed，旧面在位也不能顶替。
    """
    present = [path.is_file() for path in paths]
    assert all(present) or not any(present), (
        f"旧 console 面残缺（部分文件缺失）：{[str(p) for p in paths]}"
    )
    return all(present)


def test_single_source_matches_exports():
    data = _brand_json()
    assert BRAND_NAME_EN == data["name_en"] == "Jarvis"
    assert BRAND_NAME_ZH == data["name_zh"] == "贾维斯"
    assert BRAND_LOCKUP == f"{BRAND_NAME_EN} · {BRAND_NAME_ZH}"


def test_frontend_lockup_matches_brand_json():
    """前端品牌面：ui2 主面必查、旧 wb 面在位才查（退役步6）。

    修前本门只读旧面 ``console-src/src/pages/Workbench.tsx``：ui2
    主面品牌漂移无人门，步1/8 删除落定后 ui2 齐全也 FileNotFound
    红。现 ui2 作者源必查 fail-closed——定版形态标题为
    ``JARVIS 贾维斯工作台``（大写 JARVIS + 工作台后缀，形态保护，
    不冒充 ``Jarvis · 贾维斯`` 锁文字面），故钉中文主名在位、
    旧称与错字不在；旧面在位时锁文硬编码仍与 ``src/brand.json``
    逐字一致（无账号墙后 App.tsx 只剩连模型一屏，锁文在侧栏
    Workbench.tsx），整面缺席只跳过旧面。
    """
    ui2_index = REPO / "ui2-clean" / "index.html"
    assert ui2_index.is_file(), "ui2 作者源缺失，品牌门 fail-closed"
    ui2 = _read(ui2_index)
    assert BRAND_NAME_ZH in ui2
    assert "鎏灏 LIUHAO X" not in ui2
    assert "镭灏" not in ui2

    workbench = REPO / "console-src" / "src" / "pages" / "Workbench.tsx"
    if _legacy_surface_present([workbench]):
        app_tsx = _read(workbench)
        assert BRAND_LOCKUP in app_tsx
        assert "鎏灏 LIUHAO X" not in app_tsx


def test_typo_is_gone():
    for rel in ("pyproject.toml", "src/knowledge/memory.py"):
        assert "镭灏" not in _read(REPO / rel), rel


def test_readme_states_one_main_brand_and_legacy_names():
    readme = _read(REPO / "README.md")
    head = "\n".join(readme.splitlines()[:11])
    assert head.startswith(f"# {BRAND_LOCKUP}")
    assert "唯一字面来源" in head
    assert "旧称" in head
    assert "唯一权威" not in head


def test_readme_model_claim_matches_installer_reality():
    readme = _read(REPO / "README.md")
    assert "安装包本身不包含任何模型权重" in readme


def test_installer_and_desktop_use_the_lockup():
    iss = _read(REPO / "installer" / "jarvis.iss")
    assert re.findall(r'#define AppName "([^"]+)"', iss) == [BRAND_LOCKUP]

    about = _read(REPO / "src" / "desktop" / "about.py")
    assert "from ..brand import BRAND_LOCKUP" in about
    assert "APP_NAME = BRAND_LOCKUP" in about

    for rel in ("src/desktop/app.py", "src/desktop/tray.py"):
        text = _read(REPO / rel)
        assert "BRAND_LOCKUP" in text or "APP_NAME" in text, rel


def test_diagnostic_bundle_readme_and_about_json_share_one_name():
    bundle = _read(REPO / "src" / "gateway" / "diagnostic_bundle.py")
    # APP_NAME 统一来自 brand 锁版；collect_about 仍走 desktop.about，
    # 但为避开桌面依赖改为函数内延迟导入，这里只校验两处来源都在。
    assert "from ..brand import BRAND_LOCKUP as APP_NAME" in bundle
    assert "from ..desktop.about import collect_about as _collect_about" in bundle
    assert "_README = APP_NAME" in bundle
    assert '"app": judged_text(about.get("app"), 128) or APP_NAME' in bundle


def test_gateway_and_openapi_report_the_same_version():
    main = _read(REPO / "src" / "gateway" / "main.py")
    assert "from ..version import APP_VERSION" in main
    assert "version=APP_VERSION" in main
    assert 'version="1.0.0"' not in main
    assert 'title=f"{BRAND_LOCKUP} Gateway"' in main

    openapi = _read(REPO / "openapi.yaml")
    assert f"  title: {BRAND_LOCKUP} Gateway API" in openapi
    assert f"  version: {APP_VERSION}" in openapi
    assert "api.liuhao-ai-os.com" not in openapi


def test_static_shells_use_the_lockup():
    """静态外壳品牌面：ui2 必查、旧 dist 在位才查（退役步6）。

    ui2 定版形态标题/清单名为 ``JARVIS 贾维斯工作台`` /
    ``JARVIS 工作台``（形态保护，不改字面冒充锁文），逐字钉住
    防漂移；旧 os 前端已删，旧面锁文只读正典 dist（console/，
    指纹铁律，绝不改），整面缺席跳过、残缺照报。
    """
    ui2_index = REPO / "ui2-clean" / "index.html"
    ui2_manifest_path = REPO / "ui2-clean" / "manifest.webmanifest"
    assert ui2_index.is_file(), "ui2 作者源缺失，品牌门 fail-closed"
    assert ui2_manifest_path.is_file(), "ui2 manifest 缺失，品牌门 fail-closed"
    assert f"<title>JARVIS {BRAND_NAME_ZH}工作台</title>" in _read(ui2_index)
    ui2_manifest = json.loads(_read(ui2_manifest_path))
    assert ui2_manifest["name"] == "JARVIS 工作台"
    assert ui2_manifest["short_name"] == "JARVIS"

    legacy_index = REPO / "console" / "index.html"
    legacy_manifest_path = REPO / "console" / "manifest.webmanifest"
    if _legacy_surface_present([legacy_index, legacy_manifest_path]):
        index = _read(legacy_index)
        assert f"<title>{BRAND_LOCKUP}</title>" in index
        assert f'content="{BRAND_NAME_ZH}"' in index

        manifest = json.loads(_read(legacy_manifest_path))
        assert manifest["name"] == BRAND_LOCKUP
        assert manifest["short_name"] == BRAND_NAME_ZH


def test_mobile_nav_points_at_butler():
    # wb 代控制台源码正典（旧 os 前端已删）：导航键表在 lib/nav.ts，
    # 底栏组件在 components/MobileNav.tsx，样式在 styles.css。
    # 本项是旧面专属结构（ui2 手机导航由双端全按键面覆盖），退役
    # 步6 改 present-only：整面缺席跳过、残缺照报、在位照查。
    root = REPO / "console-src" / "src"
    legacy_paths = [
        root / "lib" / "nav.ts",
        root / "components" / "MobileNav.tsx",
        root / "styles.css",
    ]
    if not _legacy_surface_present(legacy_paths):
        return
    nav = _read(root / "lib" / "nav.ts")
    assert "export const MOBILE_NAV_KEYS = [" in nav
    assert "  'butler'," in nav
    # 2026-11 Boss 定稿：底栏七项，贾维斯固定在第二项。
    assert "if (keys.length >= 7) break" in nav
    assert "return keys.slice(0, 7)" in nav

    shell = _read(root / "components" / "MobileNav.tsx")
    assert "item.key === 'butler'" in shell
    # 2026-11-12 G 组：底栏/侧栏的贾维斯入口不再写死名字，跟着可改名配置
    # （`lib/workspaceName.ts` 的 store）走；出厂默认仍是贾维斯（见 nav.ts）。
    assert "workspaceName.name_zh" in shell

    css = _read(root / "styles.css")
    assert "[data-key='butler']" in css
    assert "[data-key='workbench']" not in css


def test_third_party_trademark_notice():
    notices = _read(REPO / "packaging" / "third-party-notices.template.txt")
    assert "商标归其各自所有者所有" in notices
