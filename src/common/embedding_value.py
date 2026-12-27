"""Embedding constructor/config shape sole authority (embedding-check 20261226).

Provider returned-vector judgement stays in ``vector_value``; this
module judges what vector_value does not: embedder construction
arguments (model/base_url/api_key/timeout), pipeline chunking
parameters, single-text input, local model directory and ONNX
pooling output shape. Garbage is refused, never str()-ified.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any, Optional

from .vector_value import timeout_or_default

MAX_CHUNK_SIZE = 1_000_000


def name_or_raise(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def base_url_or_raise(value: Any) -> str:
    url = name_or_raise(value, "base_url")
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError("base_url must be an http(s) URL")
    return url.rstrip("/")


def api_key_or_raise(value: Any) -> str:
    return name_or_raise(value, "api_key")


def timeout_value(value: Any, default: float) -> float:
    """Explicit timeout: garbage/NaN/negative never reaches urlopen."""
    if value is None:
        return default
    if isinstance(value, str):
        return timeout_or_default(value, default, 0.2, 600.0)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    number = float(value)
    if not math.isfinite(number):
        return default
    return max(0.2, min(number, 600.0))


def chunk_params_or_raise(size: Any, overlap: Any, separator: Any):
    for field, item in (("chunk_size", size), ("chunk_overlap", overlap)):
        if isinstance(item, bool) or not isinstance(item, int):
            raise ValueError(f"{field} must be an integer")
    if not 1 <= size <= MAX_CHUNK_SIZE:
        raise ValueError("chunk_size out of range")
    if not 0 <= overlap < size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")
    if not isinstance(separator, str) or not separator:
        raise ValueError("separator must be a non-empty string")
    return size, overlap, separator


def text_or_raise(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("text must be a string")
    return value


def model_dir_or_raise(value: Any) -> Path:
    if isinstance(value, (str, os.PathLike)):
        return Path(value)
    raise ValueError("model_dir must be a path")


def model_dir_or_none(value: Any) -> Optional[Path]:
    try:
        return model_dir_or_raise(value)
    except ValueError:
        return None


def pooled_vectors_or_raise(rows: Any, batch: Any) -> list:
    """ONNX [CLS] pooling output: count must match the batch exactly
    (silent truncation misaligns vectors with texts) and every value
    finite (NaN rows poison search silently)."""
    if isinstance(batch, bool) or not isinstance(batch, int) or batch < 0:
        raise ValueError("batch must be a non-negative integer")
    if not isinstance(rows, (list, tuple)) or len(rows) != batch:
        raise ValueError("pooled vector count does not match batch")
    out = []
    for row in rows:
        if not isinstance(row, (list, tuple)) or not row:
            raise ValueError("pooled vector must be a non-empty sequence")
        values = []
        for item in row:
            if isinstance(item, bool) or not isinstance(item, (int, float)):
                raise ValueError("pooled vector values must be numbers")
            number = float(item)
            if not math.isfinite(number):
                raise ValueError("pooled vector values must be finite")
            values.append(number)
        out.append(values)
    return out
