"""OSS face 4-10 SBOM registration guard (2026-12-31 配套线).

Face 4-10 replacements owed SBOM npm/python registration: npm presets
(chrome-devtools-mcp/promptfoo/biome), frontend deps
(echarts/zrender/tslib), python preset/optional extra
(scrapling/dbos/psycopg) and CI gate binaries (gitleaks/trivy) were
invisible to cyclonedx-py requirements mode. They are now registered
deterministically in scripts/generate_sbom.py OSS_FACE_COMPONENTS
with honest CycloneDX scope, cross-checked against oss-registry.yaml.
This guard pins the table, the committed SBOM, and the registry so
the debt cannot silently reopen.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_generator():
    spec = importlib.util.spec_from_file_location(
        "generate_sbom", ROOT / "scripts" / "generate_sbom.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


EXPECTED = {
    "chrome-devtools-mcp": ("1.17.0", "excluded"),
    "duckdb": ("2.0.1", "optional"),
    "langgraph": ("1.3.6", "excluded"),
    "promptfoo": ("0.128.0", "excluded"),
    "echarts": ("6.1.0", None),
    "zrender": ("6.1.0", None),
    "tslib": ("2.9.1", None),
    "scrapling": ("0.5.4", "excluded"),
    "dbos": ("3.9.0", "optional"),
    "psycopg": ("3.3.8", "optional"),
    "gitleaks": ("8.30.1", "excluded"),
    "trivy": ("0.77.0", "excluded"),
    "biome": ("2.6.12", "excluded"),
    "tuf": ("7.0.1", "optional"),
    "opensandbox": ("1.3.2", "optional"),
    "securesystemslib": ("1.6.0", "optional"),
    "pi-coding-agent": ("1.11.0", "excluded"),
    "lark-cli": ("1.0.102", "excluded"),
    "discord.py": ("2.7.1", "optional"),
    "slack_sdk": ("3.53.0", "optional"),
    "aiogram": ("3.34.0", "optional"),
    "otel-collector-contrib": ("0.167.0", "excluded"),
    "github-mcp-server": ("2.4.2", "excluded"),
    "keycloak": ("26.8.4", "excluded"),
    "infisical": ("v0.167.32", "excluded"),
    "polars": ("2.2.0", "optional"),
    "context7-mcp": ("4.9.22", "excluded"),
    "temporalio": ("1.38.0", "excluded"),
    "pipecat-ai": ("1.19.0", "excluded"),
    "livekit-agents": ("1.9.8", "excluded"),
    "ollama": ("0.40.26", "excluded"),
    "llama.cpp": ("b13895", "excluded"),
    "@react-three/fiber": ("8.18.0", "excluded"),
    "deno": ("2.9.10", "excluded"),
    "ortools": ("9.15.6755", "excluded"),
    "pywhispercpp": ("1.5.3", "optional"),
    "tauri": ("2.13.1", "excluded"),
    "netbird": ("0.86.1", "excluded"),
    "google-workspace-cli": ("0.22.5", "excluded"),
    "msgspec": ("0.23.0", "excluded"),
    "aiofiles": ("25.1.0", "excluded"),
    "a2ui": ("0.10.0", "excluded"),
    "ag-ui": ("1.0.1", "excluded"),
    "assistant-ui": ("0.16.4", "excluded"),
    "anarlog": ("2.0.22", "excluded"),
    "astryx": ("0.7.37", "excluded"),
    "caddy": ("2.11.9", "excluded"),
    "caveman": ("5.1.0", "excluded"),
    "conductor": ("2.1.0", "excluded"),
    "excalidraw": ("0.18.1", "excluded"),
    "geopy": ("2.5.0", "excluded"),
    "google/skills": ("6b178b3d204f", "excluded"),
    "homeassistant": ("2026.12.4", "excluded"),
    "last30days": ("0de4243f9600", "excluded"),
    "leaflet": ("1.9.4", "excluded"),
    "loguru": ("0.8.0", "excluded"),
    "mermaid": ("13.0.0", "excluded"),
    "miniskydive": ("0.2.1", "excluded"),
    "obsidian-skills": ("1.2.4", "excluded"),
    "open-code-review": ("1.15.7", "excluded"),
    "pansalegrand": ("0.7.3-dev.14", "excluded"),
    "pendulum": ("3.3.0", "excluded"),
    "pyinstrument": ("5.1.4", "excluded"),
    "textual": ("8.2.8", "excluded"),
    "watchdog": ("7.1.1", "excluded"),
    "xmltodict": ("1.1.1", "excluded"),
    "stitch-skills": ("1.0.0", "excluded"),
    "security-audit-skill": ("ff8913ca", "excluded"),
    "uptime-kuma": ("2.5.14", "excluded"),
}


def test_face_table_covers_face4_to_10_with_honest_scope():
    gen = _load_generator()
    table = {name: (version, scope)
             for name, version, _lic, _purl, _desc, _src, _cat, scope
             in gen.OSS_FACE_COMPONENTS}
    assert table == EXPECTED


def test_committed_sbom_carries_face_components():
    sbom = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text(
            encoding="utf-8"))
    by_name = {c["name"]: c for c in sbom["components"]}
    for name, (version, scope) in EXPECTED.items():
        assert name in by_name, f"{name} missing from committed SBOM"
        assert by_name[name]["version"] == version
        assert by_name[name].get("scope") == scope
        assert {"name": "liuhao:category", "value": "oss-face"} in \
            by_name[name].get("properties", [])
    # Dual-license biome must be a CycloneDX expression, not a fake id.
    assert by_name["biome"]["licenses"] == [
        {"expression": "MIT OR Apache-2.0"}]


def test_face_table_matches_oss_registry_single_ledger():
    gen = _load_generator()
    for (name, version, license_id, _purl, _desc, _src,
         category, _scope) in gen.OSS_FACE_COMPONENTS:
        registered = gen.oss_registry_category(category).get(name)
        assert registered == (version, license_id), (
            f"{name} registry drift: {registered} != "
            f"{(version, license_id)}")


def test_verify_passes_on_committed_sbom():
    gen = _load_generator()
    assert gen.verify(
        ROOT / "docs/compliance/sbom-cyclonedx.json") == 0
