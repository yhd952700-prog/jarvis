"""Five-pages preview per-page fix guard (reliability-11596732).

Preview must probe each page's real backend route read-only, label
401/404/unreachable honestly, never fake data, and its three local
tools must actually compute (run under node, not string matching).
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "docs" / "five-pages-preview-20261231.html").read_text(encoding="utf-8")

PAGES = {
    "apps": "/v1/connect-apps/summary",
    "skills": "/v1/skills/library/catalog",
    "tools": "/v1/text-tools/catalog",
    "chat": "/v1/channels",
    "memory": "/v1/memory/entries",
}


def test_each_page_probes_real_route_and_labels_honestly():
    for page_id, route in PAGES.items():
        assert f"id:'{page_id}'" in HTML, page_id
        assert f"api:'{route}'" in HTML, route
    # 401 (auth), 404 (old gateway), unreachable are distinct honest states
    for marker in ("要鉴权", "旧版，没有这条路由", "探不到网关", "不拿样例冒充"):
        assert marker in HTML, marker
    # stale probe response must not overwrite a newer page (batch30 lesson)
    assert "seq!==probeSeq" in HTML
    # default page is the first page, not memory
    assert "let cur='apps'" in HTML
    # preview never claims to replace the liked workbench
    assert "不替换定版工作台" in HTML and "未定版" in HTML
    # fake entries labelled: PE needs backend, chat/memory local-only
    assert "PE 检查" in HTML and "本地预览" in HTML


def test_local_tools_actually_compute_under_node():
    node = shutil.which("node")
    assert node, "node required to prove preview tools run"
    script = re.search(r"<script>(.*)</script>", HTML, re.S).group(1)
    pure = script[script.index("function priceExtract"):script.index("const API=")]
    probe = pure + """
const out = {
  prices: priceExtract('From $7.19/pc EXW, pack ¥1,200 and $3'),
  tomorrow: naturalDate('明天', '2026-12-31T10:00:00'),
  nextWed: naturalDate('下周三', '2026-12-31T10:00:00'),
  plus3: naturalDate('3天后', '2026-12-31T10:00:00'),
  bogus: naturalDate('随便', '2026-12-31T10:00:00'),
  headers: headerCheck('X-A: 1\\nx-a: 2\\nContent-Type: text/html'),
};
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, "-e", probe], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["prices"] == ["$7.19/pc", "¥1,200", "$3"], out
    assert out["tomorrow"] == "2027-01-01", out
    # 2026-12-31 is Thursday; 下周三 = 2027-01-06
    assert out["nextWed"] == "2027-01-06", out
    assert out["plus3"] == "2027-01-03", out
    assert out["bogus"] is None, out
    assert out["headers"] == {"n": 3, "dups": ["x-a"]}, out
