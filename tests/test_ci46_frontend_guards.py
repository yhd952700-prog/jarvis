"""ci46-frontend guards (CI 52523434464 frontend cluster).

Root causes: beauty6 b250-b269 jc-* steward rows grew author
source past the perf budget and the exact innerHTML/listener
count pins, 19 steward strings lacked EN entries, the built SW
precache revision went stale, and registered ported-module SBOM
names (paperclip/email-rules-judgement) read as labelled secrets
to the generic secret judgement, failing the Windows SBOM
component gate while matching a fresh generation. Shape
unchanged; see docs/NO-VISUAL-CHANGE-ci46-frontend-20261226.md.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_ci46_sbom_slug_names_pass_secret_shapes_still_refuse():
    from src.common.sbom_value import judged_sbom_text

    for name in (
        "paperclip/dual-engine-email-rules-judgement",
        "paperclip/dual-engine-name-clean-judgement",
        "paperclip/email_rules_judgement",
        "paperclip/name_clean_judgement",
        "@fullcalendar/core",
    ):
        assert judged_sbom_text(name) == name, name
    for secret in (
        "sk-" + "a" * 40,
        "api-key-ab12cd34ef56",
        "password/hunter2value",
        "sk- " + "a" * 40,
    ):
        assert judged_sbom_text(secret) is None, secret


def test_ci46_budget_registered_with_headroom():
    budget = json.loads(
        (ROOT / "frontend/gates/perf-budget.json").read_text(
            encoding="utf-8"))
    assert budget["author_source_raw_bytes"] == 2422000
    assert budget["first_screen_html_raw_bytes"] == 3025000
    assert budget["first_screen_html_gzip_bytes"] == 755000
    assert "ci46-frontend" in budget["$comment"]


def test_ci46_steward_i18n_entries_present():
    en = json.loads(
        (ROOT / "frontend/src/workbench/locales/en.json").read_text(
            encoding="utf-8"))
    for key in ("兜底管家：已记", "限流管家：已记", "熔断管家：已记"):
        assert en[key].endswith("steward: logged"), key
    for rel in ("ui2-clean/assets/en-dict.js",
                "ui2-workbench/assets/en-dict.js"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "兜底管家：已记" in text, rel
