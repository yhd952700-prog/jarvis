"""Frontend count-pin consistency guard (backlog cluster5).

Root cause of the frontend/ui CI cluster: the same author-source
count (innerHTML / addEventListener) is exact-pinned in many guard
files; a panel landing updated some pins and missed others, so a
dozen tests went red over one stale number. This guard makes the
pins agree with each other: updating one file without the rest
fails here first, naming every dissenting file.

Scopes: five-islands pins include the host-settings chunk
(addEventListener 404); every other file pins the plain author
source (402). InnerHTML pins are one scope everywhere (138).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / "tests"
SELF = Path(__file__).name
PIN = re.compile(r'count\("(innerHTML|addEventListener)"\)\s*==\s*(\d+)')


def _pins():
    out = {}
    for path in sorted(TESTS.glob("test_*.py")):
        if path.name == SELF:
            continue
        for metric, value in PIN.findall(
                path.read_text(encoding="utf-8", errors="ignore")):
            value = int(value)
            if value < 100:  # scoped zero/one assertions, not totals
                continue
            scope = "five-islands" if "five_islands" in path.name else "plain"
            out.setdefault((metric, scope), {}).setdefault(
                value, []).append(path.name)
    return out


def test_frontend_count_pins_agree_within_scope():
    pins = _pins()
    assert pins, "no frontend count pins found; guard is blind"
    for (metric, scope), by_value in sorted(pins.items()):
        assert len(by_value) == 1, (
            f"{metric} pins disagree in {scope} scope: "
            + "; ".join(f"{v} in {sorted(set(f))}"
                        for v, f in sorted(by_value.items())))


def test_frontend_count_pins_present_both_metrics():
    pins = _pins()
    assert ("innerHTML", "plain") in pins
    assert ("addEventListener", "plain") in pins
    assert ("addEventListener", "five-islands") in pins
