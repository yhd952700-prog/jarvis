"""Local-model verdict shape judgement (localmodel-check 20261226).

Sole authority for cleaning the TS local-model core verdicts on the
Python adapter side: assess rows / ready / status tier / pick and
route chosen / error_code / needs_pick. Judgement itself stays in
the TS core; this module only refuses garbage shapes fail-closed —
a "false" string never reads ready, unknown backends/tiers/codes
never ride through, and a garbage ``chosen`` never falls through
to the llama_cpp load path. Probe model names are cleaned here so
container reprs never reach the status surface.
"""
from __future__ import annotations

from typing import Any, Optional

BACKENDS = ("stub", "ollama", "llama_cpp")
REAL_BACKENDS = ("ollama", "llama_cpp")
TIERS = ("test_double", "engine_missing", "model_missing", "available",
         "daemon_unreachable", "no_model_pulled", "daemon_not_running")
STATUS_TIERS = ("available", "installed_no_model", "engine_missing")
MODEL_SOURCES = ("stub_echo", "llama_path", "probe_first", "configured",
                 "none")
DETAIL_KINDS = ("stub_detail", "llama_engine_missing",
                "llama_model_missing", "llama_available",
                "ollama_probe_message", "ollama_probe_failed")
ERROR_CODES = ("empty_prompt", "no_local_model", "unknown_backend")


def _clean_row(row: Any) -> Optional[dict[str, Any]]:
    if type(row) is not dict:
        return None
    backend = row.get("backend")
    tier = row.get("tier")
    source = row.get("model_source")
    detail = row.get("detail_kind")
    if type(backend) is not str or backend not in BACKENDS \
            or type(tier) is not str or tier not in TIERS \
            or type(source) is not str or source not in MODEL_SOURCES \
            or type(detail) is not str or detail not in DETAIL_KINDS:
        return None
    return {
        "backend": backend,
        "tier": tier,
        "available": row.get("available") is True,
        "model_source": source,
        "detail_kind": detail,
    }


def assess_verdict(raw: Any) -> dict[str, Any]:
    """Clean an assess verdict; garbage reads not-ready, never crashes."""
    if type(raw) is not dict:
        raw = {}
    rows = []
    seen = set()
    backends = raw.get("backends")
    if type(backends) is list:
        for row in backends:
            cleaned = _clean_row(row)
            if cleaned and cleaned["backend"] not in seen:
                seen.add(cleaned["backend"])
                rows.append(cleaned)
    ready = raw.get("ready") is True and any(
        r["backend"] in REAL_BACKENDS and r["available"] for r in rows)
    tier = raw.get("status_tier")
    if type(tier) is not str or tier not in STATUS_TIERS \
            or (tier == "available") != ready:
        tier = "available" if ready else "engine_missing"
    pick = raw.get("pick")
    if type(pick) is not str or pick not in REAL_BACKENDS or not any(
            r["backend"] == pick and r["available"] for r in rows):
        pick = None
    return {"backends": rows, "ready": ready,
            "status_tier": tier, "pick": pick}


def route_verdict(raw: Any) -> dict[str, Any]:
    """Clean a route verdict; garbage fails closed as unknown_backend."""
    if type(raw) is not dict:
        raw = {}
    error = raw.get("error_code")
    chosen = raw.get("chosen")
    needs_pick = raw.get("needs_pick") is True
    if error is not None and error not in ERROR_CODES:
        error, chosen, needs_pick = "unknown_backend", None, False
    if error is None and not needs_pick and chosen not in BACKENDS:
        error, chosen = "unknown_backend", None
    return {"chosen": chosen if error is None else None,
            "error_code": error, "needs_pick": needs_pick and error is None}


def probe_first_model(models: Any) -> Optional[str]:
    """First probed model name, only a bounded single-line string."""
    if type(models) is not list or not models:
        return None
    first = models[0]
    if type(first) is not str:
        return None
    cleaned = first.strip()
    if not cleaned or len(cleaned) > 200 or any(
            ord(ch) < 32 or ord(ch) == 127 for ch in cleaned):
        return None
    return cleaned


__all__ = ["assess_verdict", "route_verdict", "probe_first_model",
           "judged_local_model_load", "local_model_may_load",
           "judged_offline_session", "session_may_claim_offline",
           "BACKENDS", "REAL_BACKENDS"]


# --- Ollama audit 20261229: local-model load/residency judgement ---
# Ollama (MIT runtime; weights carry their own licences, cloud is
# ToS) loads a named model and keeps it resident per keep_alive
# (default 5m, -1 forever). Jarvis sole authority here: no owner
# pick never loads (no default model preselected, probed-first is
# not a pick), unchecked weights licence never loads, a model
# larger than free memory never loads, and residency is bounded
# (0..3600s; forever/over-hour refused). Garbage reads None.
MAX_KEEP_ALIVE_SECONDS = 3600


def judged_local_model_load(owner_picked: Any, weights_licence_checked: Any,
                            model_mb: Any, free_mb: Any,
                            keep_alive_seconds: Any) -> Optional[str]:
    if type(owner_picked) is not bool \
            or type(weights_licence_checked) is not bool:
        return None
    for value in (model_mb, free_mb, keep_alive_seconds):
        if type(value) is not int:
            return None
    if model_mb <= 0 or free_mb <= 0 or keep_alive_seconds < -1:
        return None
    if not owner_picked:
        return "refuse_no_owner_pick"
    if not weights_licence_checked:
        return "refuse_weights_licence_unchecked"
    if model_mb > free_mb:
        return "refuse_too_large"
    if keep_alive_seconds < 0 \
            or keep_alive_seconds > MAX_KEEP_ALIVE_SECONDS:
        return "refuse_unbounded_residency"
    return "load_bounded"


def local_model_may_load(owner_picked: Any, weights_licence_checked: Any,
                         model_mb: Any, free_mb: Any,
                         keep_alive_seconds: Any) -> bool:
    return judged_local_model_load(
        owner_picked, weights_licence_checked, model_mb, free_mb,
        keep_alive_seconds) == "load_bounded"


# --- Jan audit 20261229: offline-session claim judgement ---
# Jan (Apache-2.0 + attribution requested; model weights carry
# their own licences) sells "100% offline" while also offering
# cloud providers, remote MCP and a local API server. Jarvis
# sole authority here: a session may claim offline only when the
# provider is local, the model is already downloaded, no remote
# MCP is attached, and any local API binds loopback only. Cloud
# or remote MCP is egress and never wears the offline label.
# Garbage reads None and never claims offline.
OFFLINE_PROVIDERS = ("local", "cloud")


def judged_offline_session(provider: Any, model_downloaded: Any,
                           remote_mcp: Any,
                           api_loopback_only: Any) -> Optional[str]:
    if type(provider) is not str or provider not in OFFLINE_PROVIDERS:
        return None
    for value in (model_downloaded, remote_mcp, api_loopback_only):
        if type(value) is not bool:
            return None
    if provider == "cloud":
        return "refuse_cloud_provider"
    if remote_mcp:
        return "refuse_remote_mcp"
    if not model_downloaded:
        return "refuse_model_not_local"
    if not api_loopback_only:
        return "refuse_api_exposed"
    return "offline_local"


def session_may_claim_offline(provider: Any, model_downloaded: Any,
                              remote_mcp: Any,
                              api_loopback_only: Any) -> bool:
    return judged_offline_session(
        provider, model_downloaded, remote_mcp,
        api_loopback_only) == "offline_local"
