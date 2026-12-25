"""OSS queue B (2026-12-25) guards: zizmor/hypothesis dev-only pins,
no workflow_dispatch input templated directly into run blocks
(zizmor template-injection), queue doc present."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_dev_only_pins_registered():
    py = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    reg = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert '"zizmor==1.33.1"' in py and "name: zizmor" in reg
    # hypothesis already integrated (runtime dep for CI collection)
    assert '"hypothesis>=6.100"' in py and reg.count("- name: hypothesis") == 1
    runtime = py.split("[project.optional-dependencies]")[0]
    assert "zizmor" not in runtime


def test_no_input_template_injection_in_run_blocks():
    bad = []
    for wf in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        in_run = False
        run_indent = 0
        for i, line in enumerate(wf.read_text(encoding="utf-8").splitlines(), 1):
            m = re.match(r"^(\s*)run:\s*\|", line)
            if m:
                in_run, run_indent = True, len(m.group(1))
                continue
            if in_run:
                if line.strip() and len(line) - len(line.lstrip()) <= run_indent:
                    in_run = False
                elif "${{" in line and ("inputs." in line or "github.event" in line):
                    bad.append(f"{wf.name}:{i}")
    assert bad == [], f"template injection in run blocks: {bad}"


def test_queue_doc_present():
    doc = (ROOT / "docs" / "OSS-QUEUE-B-20261225.md").read_text(encoding="utf-8")
    for token in ("hacker", "whitehat", "ECC", "NVIDIA", "zizmor", "hypothesis"):
        assert token.lower() in doc.lower()
