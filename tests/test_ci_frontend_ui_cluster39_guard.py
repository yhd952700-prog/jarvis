"""cluster39: external-load counting must finish on shipped-size
assets. The counting alternation tries ~100 branches at every
position; on the shipped 3.4MB monaco chunk the whole-text scan
took >110s under load and measure_budget (which scans ~15MB of
shipped text) timed out instead of giving a verdict. Large texts
now count merged +/-2KB windows around cheap candidate triggers
(every counted form carries an external URL or stun/turn after
normalisation); small texts keep the exact whole-text scan.
"""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
U = "https://cdn.example/x"


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_small_text_forms_still_count_exactly():
    mod = _module()
    for text, want in (
            (f'<script src="{U}.js"></script>', 1),
            ('<img src="//cdn.example/x.png">', 1),
            (f'fetch("{U}")', 1),
            (f'<a href="{U}">nav</a>', 0),
            ('fetch("/v1/local")', 0),
            ('<iframe srcdoc="&lt;img src=&quot;'
             'https://cdn.example/x.png&quot;&gt;"></iframe>', 1),
            (f"el.src='{U}.js'; fetch('{U}')", 2),
            ('x={urls:["stun:stun.example:19302"]}', 1),
            ('new WebSocket("wss://socket.example/ws")', 1),
            (f'@import "{U}.css";', 1),
            (f'url({U}.png)', 1),
            (f'url({U}.woff2)', 0),
    ):
        assert mod._external_load_count(text) == want, text


def test_large_text_counts_loads_in_candidate_windows():
    mod = _module()
    pad = "var a=1;" * 40000  # 320KB, over the window threshold
    big = (pad + f'<script src="{U}.js"></script>' + pad
           + f"fetch('{U}')" + pad
           + '<img src="//cdn.example/x.png">' + pad
           + f'<a href="{U}">nav</a>' + pad)
    assert mod._external_load_count(big) == 3


def test_large_text_without_candidates_scans_nothing():
    mod = _module()
    seen = []
    real = mod._count_external_loads
    mod._count_external_loads = lambda t: seen.append(len(t)) or real(t)
    try:
        assert mod._external_load_count("var a=1;" * 40000) == 0
        assert seen == []
        # Sparse candidates: scanned windows stay a small
        # fraction of the whole text (the timeout root cause).
        big = "var a=1;" * 40000 + f'<script src="{U}.js"></script>' \
            + "var a=1;" * 40000
        assert mod._external_load_count(big) == 1
        assert sum(seen) < len(big) // 4
    finally:
        mod._count_external_loads = real
