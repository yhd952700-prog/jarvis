"""开源队列复核 C 片守卫（2026-12-25）：未建4 + 架构触发逐项。

触发未满足的件不得悄悄进依赖清单冒充已建；llama.cpp 已真集成
但只许在可选 extra（权重不进仓）；批量余弦与标量逐行等价。
任一触发满足并真集成时，先更新登记表
（docs/CANDIDATE-UI-QUEUE-20261223.md C 片节）与本守卫，
再加依赖/路由，不得反序。
"""
from __future__ import annotations

import math
import random
import re
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent

# 未建4（需求/账号/许可触发未满足）+ 未触发架构件：不得进清单。
FORBIDDEN_DEPS = (
    # 未建4
    "moviepy", "auto-editor", "auto_editor", "owncast", "remotion",
    "pedalboard", "magenta", "musicgen", "audiocraft", "demucs",
    "basic-pitch", "basic_pitch",
    # 架构触发未满足（nats-py 客户端库 2026-12-30 Hughes 热门令
    # 已真集成并登记 oss-registry，移出禁单；JetStream 消息队列
    # 触发仍未满足，EventBus 唯一权威不变）
    "cr-sqlite", "crsqlite", "extism", "wasmtime",
    "velopack", "litestream", "sqlite-vec", "sqlite_vec",
    "hocuspocus", "yjs",
    # B 片复核补覆盖（2026-12-25）：语义薄切片/开发期登记件，
    # 真引入前先更新登记与本守卫，不得未登记先加依赖。
    "openfeature", "openfeature-sdk", "tuspy", "@tus/server",
    "@tus/file-store", "locust", "toxiproxy", "py-spy",
    "hyperfine", "lighthouse", "atlas", "@ariga/atlas",
)

REGISTER_ITEMS = (
    "短视频剪辑", "直播助手", "作曲", "混音",
    "cr-sqlite", "Extism", "Wasmtime", "OpenTelemetry", "NATS",
    "Velopack", "OpenFeature", "Locust", "Toxiproxy", "Atlas",
    "Yjs", "tus", "i18next", "llama.cpp", "Litestream",
    "sqlite-vec",
)


def _manifest_texts() -> dict:
    names = ("pyproject.toml", "requirements.txt",
             "frontend/package.json", "sidecar/package.json")
    return {n: (REPO / n).read_text(encoding="utf-8") for n in names}


def _dep_hits(texts: dict) -> list:
    hits = []
    for name, text in texts.items():
        low = text.lower()
        for dep in FORBIDDEN_DEPS:
            # 依赖声明形态：引号内以包名开头（版本约束/分隔符后随），
            # 注释里提及候选名不算引入。
            if re.search(r'["\']' + re.escape(dep) +
                         r'(\s|["\'<>=!~;\[@])', low):
                hits.append(f"{name}:{dep}")
    return hits


def test_untriggered_items_absent_from_dependency_manifests():
    assert _dep_hits(_manifest_texts()) == [], (
        "未建4/未触发架构件触发条件未满足，不得引入依赖清单；"
        "真集成前先更新登记表与本守卫")


def test_dep_matcher_actually_bites():
    fake = {"pyproject.toml": 'dependencies = ["moviepy>=2", "yjs"]\n'
                              '# 注释提及 pedalboard 不算引入\n'}
    hits = _dep_hits(fake)
    assert "pyproject.toml:moviepy" in hits
    assert "pyproject.toml:yjs" in hits
    assert not any("pedalboard" in h for h in hits)


def test_llama_cpp_only_in_optional_extra():
    data = tomllib.loads(
        (REPO / "pyproject.toml").read_text(encoding="utf-8"))
    core = " ".join(data["project"]["dependencies"]).lower()
    assert "llama" not in core, "llama-cpp-python 不得进运行期依赖"
    extras = data["project"]["optional-dependencies"]
    assert any("llama-cpp-python" in d.lower()
               for d in extras.get("local-model", [])), (
        "llama.cpp 真集成面（可选 extra local-model）不得悄悄下线")
    # 权重不进仓：仓库内无 GGUF 文件（稀疏检出下只查已检出面，
    # 完整树由协调员合并后全量回归复核）。
    assert list(REPO.rglob("*.gguf")) == []


def test_register_section_lists_every_item():
    doc = (REPO / "docs" / "CANDIDATE-UI-QUEUE-20261223.md").read_text(
        encoding="utf-8")
    assert "开源队列复核 C 片" in doc
    section = doc.split("开源队列复核 C 片", 1)[1].split("## 纪律", 1)[0]
    missing = [item for item in REGISTER_ITEMS if item not in section]
    assert missing == [], f"C 片登记缺项：{missing}"
    assert "82+0+16+4=102" in section.replace(" ", "")


def test_batch_cosine_matches_scalar_row_by_row():
    from src.common.cosine import (cosine_similarity,
                                   cosine_similarity_batch)
    rng = random.Random(20261225)
    query = [rng.gauss(0, 1) for _ in range(512)]
    rows = [[rng.gauss(0, 1) for _ in range(512)] for _ in range(120)]
    rows += [
        query, [0.0] * 512, [1e200] * 512, [1e-200] * 512,
        [float("nan")] + [0.0] * 511, [float("inf")] + [0.0] * 511,
        ["1.5"] * 512, [None] * 512, {"a": 1}, [1.0] * 100,
        "not-a-vector", None, [True] * 512, [1 + 2j] * 512,
        [10 ** 400] * 512, (1.0,) * 512, [[1.0]] * 512,
    ]
    batch = cosine_similarity_batch(query, rows)
    scalar = [cosine_similarity(query, row) for row in rows]
    assert len(batch) == len(rows)
    for got, want in zip(batch, scalar):
        assert math.isclose(got, want, rel_tol=1e-9, abs_tol=1e-12), (
            got, want)
    assert cosine_similarity_batch(query, []) == []
    assert cosine_similarity_batch([], rows[:2]) == [0.0, 0.0]
    assert cosine_similarity_batch([0.0, 0.0],
                                   [[1.0, 0.0]]) == [0.0]
    # 超大 int 损坏行标量面亦 fail-closed 不抛（真缺陷回归）。
    assert cosine_similarity([1.0, 0.0], [10 ** 400, 0]) == 0.0


def test_vector_store_search_uses_batch_and_matches_scalar():
    from src.common.cosine import cosine_similarity
    from src.knowledge.vector_store import VectorStore
    rng = random.Random(42)
    store = VectorStore()
    query = [rng.gauss(0, 1) for _ in range(64)]
    for i in range(60):
        store.insert(f"doc-{i}",
                     [rng.gauss(0, 1) for _ in range(64)],
                     {"space_id": "s1" if i % 2 else "s2"})
    store.insert("exact", list(query), {"space_id": "s1"})
    # chunk-check: a nan embedding is refused at insert; a damaged
    # row can only be legacy/corrupt storage, so inject it behind
    # the validated face and prove search still scores it safely.
    with pytest.raises(ValueError):
        store.insert("damaged", [float("nan")] * 64,
                     {"space_id": "s1"})
    with store._lock:
        store._store["damaged"] = (
            [float("nan")] * 64, {"space_id": "s1"})
    hits = store.search(query, top_k=5, space_id="s1")
    assert hits[0][0] == "exact"
    assert math.isclose(hits[0][1], 1.0, abs_tol=1e-12)
    assert all(meta.get("space_id") == "s1" for _, _, meta in hits)
    for doc_id, score, _meta in hits:
        stored = store.get(doc_id)
        assert stored is not None
        assert math.isclose(
            score, cosine_similarity(query, stored[0]),
            rel_tol=1e-9, abs_tol=1e-12)


def test_i18next_pinned_and_registered():
    """i18next 已真集成（界面线）：钉版与登记必须在位（B 片纠正）。"""
    import json
    pkg = json.loads(
        (REPO / "frontend/package.json").read_text(encoding="utf-8"))
    assert pkg["dependencies"]["i18next"] == "26.3.4"
    reg = (REPO / "oss-registry.yaml").read_text(encoding="utf-8")
    assert "name: i18next" in reg
    assert "version: 26.3.4" in reg.split("name: i18next", 1)[1][:400]


def test_b_section_lists_every_item():
    doc = (REPO / "docs" / "CANDIDATE-UI-QUEUE-20261223.md").read_text(
        encoding="utf-8")
    assert "触发队列 B 片复核" in doc
    section = doc.split("触发队列 B 片复核", 1)[1].split("## 纪律", 1)[0]
    missing = [item for item in REGISTER_ITEMS if item not in section]
    assert missing == [], f"B 片登记缺项：{missing}"
