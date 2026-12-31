"""Local small-model harness (FULLMARKS Step2 E15).

A local model is the part of degraded mode that still answers questions
when the network is gone. This harness is deliberately small:

* backends are pluggable; the harness never pretends a backend exists
  when it does not (``available_backends()`` reports each backend with
  an honest reason);
* ``llama_cpp`` — a GGUF model loaded through ``llama_cpp`` (lazy
  import; the package is NOT a repo dependency). Model path comes from
  ``JARVIS_LOCAL_MODEL_PATH`` or the constructor. Load / generate /
  unload are explicit so a small model can be verified once and then
  released on this 1.5-core host;
* ``ollama`` — the already-registered local provider (``OllamaProvider``,
  ``probe_ollama``); used only when a local Ollama daemon actually
  answers;
* ``stub`` — a deterministic test double, available only when explicitly
  requested. It is labelled ``stub: true`` in every response and is
  NEVER used as a silent fallback: asking for a real local answer with
  no real backend raises ``LocalModelError`` instead of returning a
  fake answer.

No large model is downloaded by this module, and no host is bought.
The one live verification (a small open model, single Q&A) is recorded
in the Wave 4 execution notes, not hidden inside a test.

Backend availability judgement (stub/llama_cpp/ollama tiering, status
total tier and ready flag, default-backend pick, generate routing
empty-prompt / explicit / unknown / no-local-model verdicts) is the
TS core ``sidecar/src/local-model.ts`` (IPC ``local.model``,
dual-engine 74A) sole authority; this module is the adapter: package
and model-file probes, the ollama daemon probe, model path/name,
prompt text, probe message text and all execution stay Python.
Model paths, model names, prompt content and credentials never cross
IPC (only presence booleans, the probe-state enum string and the
requested backend name). Core unavailable fails closed: the call
raises, no availability verdict is fabricated.
"""

from __future__ import annotations

import importlib.util
import os
import threading
import time
from typing import Any, Dict, List, Optional

from src.common import fallback_value as _fv
from src.common import localmodel_value as _lmv
from src.common import offline_value as _ov

#: Env var carrying the GGUF model file for the llama_cpp backend.
MODEL_PATH_ENV = "JARVIS_LOCAL_MODEL_PATH"
#: Env var carrying the Ollama model name for the ollama backend.
OLLAMA_MODEL_ENV = "JARVIS_LOCAL_OLLAMA_MODEL"


class LocalModelError(RuntimeError):
    """No usable local model backend (honest unavailability, not a fake)."""

    def __init__(self, message: str, *, code: str = "no_local_model") -> None:
        super().__init__(_ov.error_message(message))
        self.code = _ov.error_code(code)


def _local_model_call(method: str, facts: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.local_model import GLOBAL_SPACE, default_client

    return default_client().call(method, GLOBAL_SPACE, facts)


class LocalModelHarness:
    """Load / generate / unload for small local models."""

    def __init__(
        self,
        *,
        model_path: Optional[str] = None,
        ollama_model: Optional[str] = None,
        ollama_base_url: Optional[str] = None,
    ) -> None:
        # fallback-check: 配置形状先判定，list/int 不 repr 骑行进
        # 路径/模型名/URL，空值仍走 env/默认既有口径。
        self._model_path = (
            _fv.config_text(model_path, "model_path")
            or _fv.config_text(os.environ.get(MODEL_PATH_ENV), MODEL_PATH_ENV))
        self._ollama_model = (
            _fv.config_text(ollama_model, "ollama_model")
            or _fv.config_text(
                os.environ.get(OLLAMA_MODEL_ENV), OLLAMA_MODEL_ENV)
            or "qwen2.5:3b"
        )
        self._ollama_base_url = (
            _fv.config_text(ollama_base_url, "ollama_base_url")
            or _fv.config_text(
                os.environ.get("OLLAMA_BASE_URL"), "OLLAMA_BASE_URL")
            or None)
        self._lock = threading.Lock()
        self._llm: Any = None
        self._loaded_backend: Optional[str] = None
        self._loaded_model: Optional[str] = None

    # -- availability (TS sole authority; adapter below) -----------------
    def _assess(self) -> Any:
        """Probe facts in Python, judgement in the TS core.

        Returns (verdict, rendered backend rows). Model path/name and
        probe message text are rendered here from the verdict's
        model_source / detail_kind and never cross IPC.
        """
        spec = importlib.util.find_spec("llama_cpp")
        model_file_present = bool(self._model_path) and os.path.isfile(
            self._model_path)
        probe_ok = True
        probe_state: Optional[str] = None
        probe_has_models = False
        probe_first_model: Any = None
        probe_message = ""
        probe_error = ""
        try:
            from src.ai.sensitive_routing import probe_ollama

            probe = probe_ollama(base_url=self._ollama_base_url)
            state = probe.state.value
            probe_state = state if isinstance(state, str) else None
            models = getattr(probe, "models", None)
            probe_first_model = _lmv.probe_first_model(models)
            probe_has_models = probe_first_model is not None
            probe_message = _fv.detail(probe.message)
        except Exception as exc:  # noqa: BLE001 - probe failure is unavailability
            probe_ok = False
            probe_error = _fv.detail(exc)
        verdict = _lmv.assess_verdict(_local_model_call("assess", {
            "llama_spec_present": spec is not None,
            "llama_model_file_present": model_file_present,
            "ollama_probe_ok": probe_ok,
            "ollama_state": probe_state,
            "ollama_has_models": probe_has_models,
        }))
        model_by_source = {
            "stub_echo": "stub-echo",
            "llama_path": self._model_path,
            "probe_first": probe_first_model,
            "configured": self._ollama_model,
            "none": None,
        }
        detail_by_kind = {
            "stub_detail": (
                "deterministic test double; labelled stub in every response"),
            "llama_engine_missing": (
                "llama_cpp package is not installed "
                "(install the local-model extra: llama-cpp-python, MIT)"),
            "llama_model_missing": (
                "no GGUF model file configured "
                f"(set {MODEL_PATH_ENV} to a local .gguf file)"),
            "llama_available": "llama_cpp installed and model file present",
            "ollama_probe_message": probe_message,
            "ollama_probe_failed": f"ollama probe failed: {probe_error}",
        }
        rows = [
            {
                "backend": row["backend"],
                "tier": row["tier"],
                "available": row["available"],
                "model": model_by_source[row["model_source"]],
                "detail": detail_by_kind[row["detail_kind"]],
            }
            for row in verdict["backends"]
        ]
        return verdict, rows

    def available_backends(self) -> List[Dict[str, Any]]:
        """Per-backend availability with a reason for each verdict."""
        return self._assess()[1]

    def has_real_backend(self) -> bool:
        """True when at least one non-stub backend can answer."""
        return bool(self._assess()[0]["ready"])

    def status(self) -> Dict[str, Any]:
        verdict, backends = self._assess()
        ready = bool(verdict["ready"])
        return {
            "tier": verdict["status_tier"],
            "offline_ready": ready,
            "loaded_backend": self._loaded_backend,
            "loaded_model": self._loaded_model,
            "backends": backends,
            "has_real_backend": ready,
        }

    # -- llama_cpp lifecycle ---------------------------------------------
    def load(self, backend: str = "llama_cpp") -> Dict[str, Any]:
        """Load the local model for ``backend`` (llama_cpp only loads)."""
        if backend != "llama_cpp":
            judged = _ov.backend_or_none(backend)
            raise LocalModelError(
                f"backend {judged or 'unknown'} has no load step "
                "(ollama is a daemon, stub needs no model)",
                code="no_load_step",
            )
        with self._lock:
            if self._llm is not None:
                return {"backend": "llama_cpp", "model": self._loaded_model,
                        "loaded": True}
            try:
                from llama_cpp import Llama
            except ImportError as exc:
                raise LocalModelError(
                    "llama_cpp is not installed; cannot load a local GGUF model",
                    code="backend_missing",
                ) from exc
            if not self._model_path or not os.path.isfile(self._model_path):
                raise LocalModelError(
                    "no GGUF model file configured "
                    f"(set {MODEL_PATH_ENV} to a local .gguf file)",
                    code="model_missing",
                )
            try:
                self._llm = Llama(
                    model_path=self._model_path, n_ctx=2048, verbose=False)
            except Exception as exc:
                raise LocalModelError(
                    f"local llama_cpp load failed: {_fv.detail(exc)}",
                    code="llama_cpp_failed") from exc
            self._loaded_backend = "llama_cpp"
            self._loaded_model = self._model_path
            return {"backend": "llama_cpp", "model": self._loaded_model,
                    "loaded": True}

    def unload(self) -> Dict[str, Any]:
        """Release the loaded model (frees RAM on this small host)."""
        with self._lock:
            was = self._loaded_model
            self._llm = None
            self._loaded_backend = None
            self._loaded_model = None
            return {"unloaded": was}

    # -- generation -------------------------------------------------------
    def generate(
        self,
        prompt: str,
        *,
        backend: Optional[str] = None,
        max_tokens: int = 128,
    ) -> Dict[str, Any]:
        """One local Q&A. Never silently substitutes the stub for a real model."""
        text = _fv.prompt(prompt)
        max_tokens = _fv.max_tokens(max_tokens)
        route = _lmv.route_verdict(_local_model_call("route", {
            "prompt_empty": not text,
            "requested_backend": backend if isinstance(backend, str) else None,
            "requested_non_string": bool(backend)
            and not isinstance(backend, str),
            "pick_computed": False,
            "pick_backend": None,
        }))
        if route["needs_pick"]:
            pick = self._assess()[0]["pick"]
            route = _lmv.route_verdict(_local_model_call("route", {
                "prompt_empty": not text,
                "requested_backend": (
                    backend if isinstance(backend, str) else None),
                "requested_non_string": bool(backend)
                and not isinstance(backend, str),
                "pick_computed": True,
                "pick_backend": pick,
            }))
        if route["error_code"] == "empty_prompt":
            raise LocalModelError("prompt is empty", code="empty_prompt")
        if route["error_code"] == "no_local_model":
            raise LocalModelError(
                "no local model backend is available "
                "(install llama_cpp + a small GGUF model, or run Ollama locally)",
                code="no_local_model",
            )
        if route["error_code"] == "unknown_backend":
            raise LocalModelError(
                f"unknown local backend {backend!r}", code="unknown_backend")
        chosen = route["chosen"]
        started = time.monotonic()
        if chosen == "stub":
            return {
                "text": f"[stub local model] {text}",
                "backend": "stub",
                "model": "stub-echo",
                "latency_ms": int((time.monotonic() - started) * 1000),
                "stub": True,
            }
        if chosen == "ollama":
            return self._generate_ollama(text, max_tokens, started)
        return self._generate_llama_cpp(text, max_tokens, started)

    def _pick_default_backend(self) -> str:
        """First available real backend; raises instead of falling back to stub."""
        pick = self._assess()[0]["pick"]
        if not pick:
            raise LocalModelError(
                "no local model backend is available "
                "(install llama_cpp + a small GGUF model, or run Ollama locally)",
                code="no_local_model",
            )
        return str(pick)

    def _generate_ollama(
        self, prompt: str, max_tokens: int, started: float
    ) -> Dict[str, Any]:
        from src.ai.providers import OllamaProvider

        provider = OllamaProvider(
            name="ollama",
            model=self._ollama_model,
            **({"base_url": self._ollama_base_url} if self._ollama_base_url else {}),
        )
        try:
            text = provider.generate(prompt, max_tokens=max_tokens)
        except Exception as exc:
            raise LocalModelError(
                f"local Ollama generation failed: {_fv.detail(exc)}",
                code="ollama_failed",
            ) from exc
        if not isinstance(text, str) or not text.strip():
            raise LocalModelError(
                "local model returned an empty response",
                code="empty_response",
            )
        return {
            "text": text,
            "backend": "ollama",
            "model": self._ollama_model,
            "latency_ms": int((time.monotonic() - started) * 1000),
            "stub": False,
        }

    def _generate_llama_cpp(
        self, prompt: str, max_tokens: int, started: float
    ) -> Dict[str, Any]:
        if self._llm is None:
            self.load("llama_cpp")
        try:
            with self._lock:
                llm = self._llm
                if llm is None:
                    raise LocalModelError(
                        "local model was unloaded", code="no_local_model")
                out = llm(prompt, max_tokens=int(max_tokens), stop=["\n\n"])
            text = _ov.model_text(out["choices"][0]["text"]) or ""
        except LocalModelError:
            raise
        except Exception as exc:
            raise LocalModelError(
                f"local llama_cpp generation failed: {_fv.detail(exc)}",
                code="llama_cpp_failed",
            ) from exc
        if not text:
            raise LocalModelError(
                "local model returned an empty response",
                code="empty_response",
            )
        return {
            "text": text,
            "backend": "llama_cpp",
            "model": self._loaded_model,
            "latency_ms": int((time.monotonic() - started) * 1000),
            "stub": False,
        }


_harness_lock = threading.Lock()
_harness: Optional[LocalModelHarness] = None


def get_local_model_harness() -> LocalModelHarness:
    """Process-wide harness singleton (tests reset it via reset_...)."""
    global _harness
    if _harness is None:
        with _harness_lock:
            if _harness is None:
                _harness = LocalModelHarness()
    return _harness


def reset_local_model_harness() -> None:
    global _harness
    with _harness_lock:
        if _harness is not None:
            try:
                _harness.unload()
            except Exception:
                pass
        _harness = None


__all__ = [
    "LocalModelError",
    "LocalModelHarness",
    "get_local_model_harness",
    "reset_local_model_harness",
]
