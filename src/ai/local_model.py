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
"""

from __future__ import annotations

import importlib.util
import os
import threading
import time
from typing import Any, Dict, List, Optional

#: Env var carrying the GGUF model file for the llama_cpp backend.
MODEL_PATH_ENV = "JARVIS_LOCAL_MODEL_PATH"
#: Env var carrying the Ollama model name for the ollama backend.
OLLAMA_MODEL_ENV = "JARVIS_LOCAL_OLLAMA_MODEL"


class LocalModelError(RuntimeError):
    """No usable local model backend (honest unavailability, not a fake)."""

    def __init__(self, message: str, *, code: str = "no_local_model") -> None:
        super().__init__(message)
        self.code = code


class LocalModelHarness:
    """Load / generate / unload for small local models."""

    def __init__(
        self,
        *,
        model_path: Optional[str] = None,
        ollama_model: Optional[str] = None,
        ollama_base_url: Optional[str] = None,
    ) -> None:
        self._model_path = model_path or os.environ.get(MODEL_PATH_ENV) or ""
        self._ollama_model = (
            ollama_model or os.environ.get(OLLAMA_MODEL_ENV) or "qwen2.5:3b"
        )
        self._ollama_base_url = ollama_base_url or os.environ.get("OLLAMA_BASE_URL")
        self._lock = threading.Lock()
        self._llm: Any = None
        self._loaded_backend: Optional[str] = None
        self._loaded_model: Optional[str] = None

    # -- availability ---------------------------------------------------
    def available_backends(self) -> List[Dict[str, Any]]:
        """Per-backend availability with a reason for each verdict."""
        backends: List[Dict[str, Any]] = [
            {
                "backend": "stub",
                "tier": "test_double",
                "available": True,
                "model": "stub-echo",
                "detail": "deterministic test double; labelled stub in every response",
            }
        ]
        # llama_cpp: package present AND a model file present.
        spec = importlib.util.find_spec("llama_cpp")
        if spec is None:
            backends.append(
                {
                    "backend": "llama_cpp",
                    "tier": "engine_missing",
                    "available": False,
                    "model": None,
                    "detail": "llama_cpp package is not installed "
                    "(install the local-model extra: llama-cpp-python, MIT)",
                }
            )
        elif not self._model_path or not os.path.isfile(self._model_path):
            backends.append(
                {
                    "backend": "llama_cpp",
                    "tier": "model_missing",
                    "available": False,
                    "model": None,
                    "detail": (
                        "no GGUF model file configured "
                        f"(set {MODEL_PATH_ENV} to a local .gguf file)"
                    ),
                }
            )
        else:
            backends.append(
                {
                    "backend": "llama_cpp",
                    "tier": "available",
                    "available": True,
                    "model": self._model_path,
                    "detail": "llama_cpp installed and model file present",
                }
            )
        # ollama: probe the local daemon (no network beyond loopback).
        try:
            from src.ai.sensitive_routing import probe_ollama

            probe = probe_ollama(base_url=self._ollama_base_url)
            state = probe.state.value
            backends.append(
                {
                    "backend": "ollama",
                    "tier": {
                        "available": "available",
                        "running_no_model": "no_model_pulled",
                        "installed_not_running": "daemon_not_running",
                        "not_installed": "engine_missing",
                    }.get(state, "daemon_unreachable"),
                    "available": state == "available",
                    "model": (
                        probe.models[0]
                        if getattr(probe, "models", None)
                        else self._ollama_model
                    ),
                    "detail": probe.message,
                }
            )
        except Exception as exc:  # noqa: BLE001 - probe failure is unavailability
            backends.append(
                {
                    "backend": "ollama",
                    "tier": "daemon_unreachable",
                    "available": False,
                    "model": None,
                    "detail": f"ollama probe failed: {exc}",
                }
            )
        return backends

    def has_real_backend(self) -> bool:
        """True when at least one non-stub backend can answer."""
        return any(
            b["backend"] != "stub" and b["available"]
            for b in self.available_backends()
        )

    def status(self) -> Dict[str, Any]:
        backends = self.available_backends()
        real = [b for b in backends if b["backend"] != "stub"]
        ready = any(b["available"] for b in real)
        # 总分档：可用 > 已装未下模型 > 引擎未装，如实不拔高。
        if ready:
            tier = "available"
        elif any(b["tier"] in ("model_missing", "no_model_pulled",
                               "daemon_not_running") for b in real):
            tier = "installed_no_model"
        else:
            tier = "engine_missing"
        return {
            "tier": tier,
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
            raise LocalModelError(
                f"backend {backend!r} has no load step (ollama is a daemon, "
                "stub needs no model)",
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
            self._llm = Llama(model_path=self._model_path, n_ctx=2048, verbose=False)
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
        text = (prompt or "").strip()
        if not text:
            raise LocalModelError("prompt is empty", code="empty_prompt")
        chosen = backend or self._pick_default_backend()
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
        if chosen == "llama_cpp":
            return self._generate_llama_cpp(text, max_tokens, started)
        raise LocalModelError(f"unknown local backend {chosen!r}", code="unknown_backend")

    def _pick_default_backend(self) -> str:
        """First available real backend; raises instead of falling back to stub."""
        for entry in self.available_backends():
            if entry["backend"] != "stub" and entry["available"]:
                return str(entry["backend"])
        raise LocalModelError(
            "no local model backend is available "
            "(install llama_cpp + a small GGUF model, or run Ollama locally)",
            code="no_local_model",
        )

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
                f"local Ollama generation failed: {exc}",
                code="ollama_failed",
            ) from exc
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
        llm = self._llm
        try:
            out = llm(prompt, max_tokens=int(max_tokens), stop=["\n\n"])
            text = str(out["choices"][0]["text"]).strip()
        except Exception as exc:
            raise LocalModelError(
                f"local llama_cpp generation failed: {exc}",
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
