#!/usr/bin/env python3
"""Generate frontend TS client from openapi.yaml (single contract)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import yaml  # noqa: E402
from src.common.backend_suggest_a import generate_ts_client  # noqa: E402

spec = yaml.safe_load((ROOT / "openapi.yaml").read_text(encoding="utf-8"))
out = ROOT / "frontend" / "src" / "generated" / "api-client.ts"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(generate_ts_client(spec), encoding="utf-8")
print(out)
