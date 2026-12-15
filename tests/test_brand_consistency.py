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


def test_single_source_matches_exports():
    data = _brand_json()
    assert BRAND_NAME_EN == data["name_en"] == "Jarvis"
    assert BRAND_NAME_ZH == data["name_zh"] == "贾维斯"
    assert BRAND_LOCKUP == f"{BRAND_NAME_EN} · {BRAND_NAME_ZH}"


def test_frontend_lockup_matches_brand_json():
    """wb 代控制台没有 ``brand.ts``（旧 os 前端已删）：锁文直接硬编码在
    工作台侧栏 ``console-src/src/pages/Workbench.tsx``（无账号墙后 App.tsx
    只剩连模型一屏）。钉住它与 ``src/brand.json`` 的锁文一致，
    且不含旧称——改名只改一处（Workbench.tsx）即改全站，不再要求前端读 json。
    """
    app_tsx = _read(REPO / "console-src" / "src" / "pages" / "Workbench.tsx")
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
    assert '"app": str(about.get("app") or APP_NAME)' in bundle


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
    # 旧 os 前端已删：锁文只读正典 dist（console/，指纹铁律，绝不改）。
    index = _read(REPO / "console" / "index.html")
    assert f"<title>{BRAND_LOCKUP}</title>" in index
    assert f'content="{BRAND_NAME_ZH}"' in index

    manifest = json.loads(_read(REPO / "console" / "manifest.webmanifest"))
    assert manifest["name"] == BRAND_LOCKUP
    assert manifest["short_name"] == BRAND_NAME_ZH


def test_mobile_nav_points_at_butler():
    # wb 代控制台源码正典（旧 os 前端已删）：导航键表在 lib/nav.ts，
    # 底栏组件在 components/MobileNav.tsx，样式在 styles.css。
    root = REPO / "console-src" / "src"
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
