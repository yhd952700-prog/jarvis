"""No shipped observability config runs at debug log level.

The otel-collector logging exporter sat in all three pipelines at
``loglevel: debug``, which prints span/log bodies into the container
log -- LLM prompts and tool payloads ride in span attributes, so the
debug exporter copied conversation content into a second, unguarded
log store. Traces already go to tempo/phoenix and metrics to
prometheus; the logging exporter only needs info-level counts.
Census every config under configs/ so the next debug level cannot
sneak back in a different file, and pin the otel pipelines so the
fix cannot be "achieved" by orphaning the logs pipeline.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIGS = ROOT / "configs"
OTEL = CONFIGS / "observability" / "otel-collector.yml"

DEBUG_LEVEL = re.compile(
    r"^\s*(?:log_?level|level|verbosity)\s*:\s*['\"]?debug['\"]?\s*$",
    re.M | re.I)


def _config_files():
    return sorted(
        p for p in CONFIGS.rglob("*")
        if p.suffix in (".yml", ".yaml") and p.is_file())


def test_no_debug_log_level_in_shipped_configs():
    files = _config_files()
    assert len(files) >= 8, files
    offenders = [
        str(p.relative_to(ROOT)) for p in files
        if DEBUG_LEVEL.search(p.read_text(encoding="utf-8"))]
    assert offenders == [], offenders


def test_otel_logging_exporter_info_and_pipelines_intact():
    text = OTEL.read_text(encoding="utf-8")
    assert re.search(r"^\s*loglevel:\s*info\s*$", text, re.M), text
    # The logs pipeline's only exporter is logging; all three
    # pipelines must still reference it (no orphaning to go green).
    assert text.count("logging]") == 3, text
    for sink in ("otlp, otlp/phoenix", "prometheus"):
        assert sink in text, sink
