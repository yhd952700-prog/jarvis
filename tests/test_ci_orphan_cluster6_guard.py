"""ci-orphan-cluster6: capability-registry.yaml 能力层不得冒充活件。

docs/spec/CAPABILITY-REGISTRY.md 已把 lcore/collaboration/organization/
enoch 标墓碑（repay4-next60 守卫），但机器可读孪生 capability-registry.yaml
的 capability-layers 仍标 IMPLEMENTED/PARTIAL + REACHABLE，roster_payload
会把这 4 个已删模块当活能力层发给前端。本守卫钉死：每层 module/tests
引用须存在，或该层 status 必须 DELETED（墓碑）；total_layers 与条目数一致。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "capability-registry.yaml"
DEAD_IDS = {"LHX-L-001", "LHX-L-002", "LHX-L-005", "LHX-L-006"}


def _layers():
    text = REGISTRY.read_text(encoding="utf-8")
    section = text.split("\n  capability-layers:\n", 1)[1].split(
        "\n  local-capabilities:", 1)[0]
    entries = []
    for chunk in re.split(r"\n  - id: ", "\n" + section)[1:]:
        entry = {"id": chunk.splitlines()[0].strip()}
        for key in ("module", "status", "tests", "reachability"):
            m = re.search(rf"^    {key}: (.+)$", chunk, re.M)
            if m:
                entry[key] = m.group(1).strip()
        entries.append(entry)
    return text, entries


def test_dead_layers_are_tombstones():
    _, entries = _layers()
    by_id = {e["id"]: e for e in entries}
    for dead in DEAD_IDS:
        assert by_id[dead]["status"] == "DELETED", by_id[dead]
        assert by_id[dead].get("reachability") != "REACHABLE", by_id[dead]


def test_live_layer_refs_exist():
    _, entries = _layers()
    bad = []
    for entry in entries:
        if entry.get("status") == "DELETED":
            continue
        for key in ("module", "tests"):
            for ref in re.findall(r"[\w./-]+\.py", entry.get(key, "")):
                if not (ROOT / ref).exists():
                    bad.append((entry["id"], ref))
    assert bad == [], bad


def test_total_layers_matches_entries():
    text, entries = _layers()
    declared = int(re.search(r"total_layers: (\d+)", text).group(1))
    assert declared == len(entries), (declared, len(entries))
