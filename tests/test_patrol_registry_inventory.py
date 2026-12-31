"""巡逻库存守卫：许可证清单不得有未登记项（语义断言，不钉计数）。

错题：巡逻线加依赖只加钉不登记 registry，连犯四轮攒下 51 项
UNREGISTERED。防再犯硬门：清单里出现 UNREGISTERED 即红，
加依赖同批必须登记 oss-registry.yaml 并再生清单。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_license_inventory_has_no_unregistered():
    data = json.loads((ROOT / "compliance" / "LICENSE-INVENTORY.json").read_text(encoding="utf-8"))
    items = data["items"] if isinstance(data, dict) else data
    unregistered = [i["name"] for i in items if i.get("license") == "UNREGISTERED"]
    assert unregistered == [], f"未登记库存未清: {unregistered}"


def test_registry_covers_inventory_names():
    import yaml

    data = json.loads((ROOT / "compliance" / "LICENSE-INVENTORY.json").read_text(encoding="utf-8"))
    items = data["items"] if isinstance(data, dict) else data
    registry = yaml.safe_load((ROOT / "oss-registry.yaml").read_text(encoding="utf-8"))
    entries = registry["components"] + registry.get("non_python_components", [])
    registered = {c["name"].lower().replace("_", "-") for c in entries}
    missing = [i["name"] for i in items if i["name"].lower().replace("_", "-") not in registered]
    assert missing == [], f"清单有、登记册没有: {missing}"
