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
    exts = {e["addsTo"]["extensible"]: e for e in model["extensions"]}
    for e in exts.values():
        assert e["addsTo"]["pack"] == "codeql/python-all"
    rows = {tuple(r) for r in exts["barrierModel"]["data"]}
    # Type must be "src": CodeQL scans the source tree where
    # src/__init__.py makes "src" the importable package and every
    # import is "src.*" or relative. The first version used the
    # installed-wheel top-level names ("common"/"gateway") and no
    # row ever matched a call (path-injection 158 -> 159 on rescan).
    assert all(r[0] == "src" for r in rows)
    assert ("src",
            "Member[common].Member[redaction]"
            ".Member[redact_log_text].ReturnValue",
            "log-injection") in rows
    assert ("src",
            "Member[gateway].Member[display]"
            ".Member[user_facing_detail].ReturnValue",
            "html-injection") in rows
    for path in (
            "Member[gateway].Member[files].Member[_resolve].ReturnValue",
            "Member[common].Member[path_guard]"
            ".Member[resolve_guarded].ReturnValue",
            "Member[ai].Member[workspace]"
            ".Member[resolve_in_workspace].ReturnValue",
            "Member[backup].Member[backup_manager]"
            ".Member[safe_join].ReturnValue",
            "Member[computer].Member[terminal].Member[workspace]"
            ".Member[resolve_inside].ReturnValue",
            "Member[model_hub].Member[weights]"
            ".Member[_safe_filename].ReturnValue",
            "Member[gateway].Member[skill_install]"
            ".Member[_guarded].ReturnValue"):
        assert ("src", path, "path-injection") in rows
    guards = {tuple(r) for r in exts["barrierGuardModel"]["data"]}
    assert all(r[0] == "src" for r in guards)
    assert ("src",
            "Member[ai].Member[workspace].Member[is_inside].Argument[1]",
            "true", "path-injection") in guards
    pack = yaml.safe_load((
        ROOT / ".github/codeql/extensions/jarvis-models"
        / "qlpack.yml").read_text("utf-8"))
    assert pack["library"] is True
    assert "codeql/python-all" in pack["dependencies"]


def test_every_model_row_resolves_to_a_real_function():
    # A row naming a renamed/deleted function silently matches nothing
    # (skill_install._inside -> _guarded did exactly that). Every
    # Member[...] chain must resolve: src/<chain[:-1]>.py exists and
    # defines chain[-1] at top level.
    import re
    model = yaml.safe_load((
        ROOT / ".github/codeql/extensions/jarvis-models"
        / "sanitizers.model.yml").read_text("utf-8"))
    for ext in model["extensions"]:
        for row in ext["data"]:
            chain = re.findall(r"Member\[([^\]]+)\]", row[1])
            assert len(chain) >= 2, row
            module = ROOT / "src" / Path(*chain[:-1]).with_suffix(".py")
            assert module.is_file(), (row, module)
            src = module.read_text("utf-8")
            assert re.search(
                rf"^(?:async )?def {re.escape(chain[-1])}\b",
                src, re.M), row
