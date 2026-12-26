"""CodeQL config guard (2026-12-26).

Pins the paths-ignore list verbatim so exclusions cannot silently
grow over production paths, and pins the central sanitizer models.
Register: CODEQL-EXCLUSION-REGISTER-20261225.md (programme dir).
"""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_IGNORE = [
    "tests/**",
    "scripts/acceptance/**",
    "src/integrations/openclaw/ts_runtime/vendor/**",
    "ui2-clean/assets/**",
    "ui2-workbench/assets/**",
    "ui2-workbench/index.html",
]

NEVER_IGNORE = ("src/**", "frontend/src/**", "ui2-clean/index.html",
                "foundation.inline.js", "sidecar/src/**")


def test_paths_ignore_pinned_verbatim():
    cfg = yaml.safe_load(
        (ROOT / ".github/codeql/codeql-config.yml").read_text("utf-8"))
    assert cfg["paths-ignore"] == EXPECTED_IGNORE
    for banned in NEVER_IGNORE:
        assert banned not in cfg["paths-ignore"]


def test_workflow_wires_config_and_model_pack():
    wf = (ROOT / ".github/workflows/codeql.yml").read_text("utf-8")
    assert "config-file: ./.github/codeql/codeql-config.yml" in wf
    # Local model packs are auto-discovered from
    # .github/codeql/extensions/; a local path in the init "packs"
    # input fails init ("is not a valid pack", run 51921054736).
    assert "packs:" not in wf
    assert (ROOT / ".github/codeql/extensions/jarvis-models"
            / "qlpack.yml").is_file()


def test_sanitizer_models_present():
    model = yaml.safe_load((
        ROOT / ".github/codeql/extensions/jarvis-models"
        / "sanitizers.model.yml").read_text("utf-8"))
    ext = model["extensions"][0]
    assert ext["addsTo"] == {"pack": "codeql/python-all",
                             "extensible": "barrierModel"}
    rows = {tuple(r) for r in ext["data"]}
    assert ("common",
            "Member[redaction].Member[redact_log_text].ReturnValue",
            "log-injection") in rows
    assert ("gateway",
            "Member[display].Member[user_facing_detail].ReturnValue",
            "html-injection") in rows
    assert ("gateway", "Member[files].Member[_resolve].ReturnValue",
            "path-injection") in rows
    pack = yaml.safe_load((
        ROOT / ".github/codeql/extensions/jarvis-models"
        / "qlpack.yml").read_text("utf-8"))
    assert pack["library"] is True
    assert "codeql/python-all" in pack["dependencies"]
